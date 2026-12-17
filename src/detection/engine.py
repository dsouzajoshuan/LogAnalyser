from collections import defaultdict, deque
from typing import Callable, Deque, Dict, List, Optional, Set, Tuple
from src.detection.models import DetectionConfig, EngineStats, ParsedAuthEvent, SecurityAlert
from src.detection.parser import parse_openssh_line
from src.detection.risk_classifier import RiskClassifier

PREDEFINED_FIXES: Dict[str, str] = {
    "brute_force": "Block the offending IP with `sudo ufw deny from <ip>` and enable fail2ban.",
    "user_enumeration": "Disable password auth in /etc/ssh/sshd_config and rate-limit SSH with ufw/fail2ban.",
    "successful_break_in": "Immediately block the IP, terminate active sessions (`pkill -u <user>`), and rotate credentials.",
    "root_login": "Set `PermitRootLogin no` in /etc/ssh/sshd_config and reload sshd (`sudo systemctl reload sshd`).",
    "distributed_attack": "Restrict SSH access by IP allowlist/VPN and enforce SSH key-only authentication.",
    "new_source": "Verify with the user that this login IP is legitimate; if not, revoke keys and reset password.",
}


class OpenSSHDetectionEngine:
    """Streaming, sliding-window OpenSSH attack detector with bounded memory and alert grouping."""

    def __init__(
        self,
        config: Optional[DetectionConfig] = None,
        on_alert: Optional[Callable[[SecurityAlert], None]] = None,
        year: int = 2026,
    ) -> None:
        self.config = config or DetectionConfig()
        self.on_alert = on_alert
        self.year = year
        self.stats = EngineStats()
        self.risk_classifier = RiskClassifier(
            use_ollama=self.config.use_ollama_risk_classifier,
            ollama_model=self.config.ollama_model,
        )

        self._ip_last_seen: Dict[str, float] = {}
        self._ip_failures: Dict[str, Deque[Tuple[float, str]]] = defaultdict(deque)
        self._ip_invalid_users: Dict[str, Deque[Tuple[float, str, str]]] = defaultdict(deque)
        self._user_failed_ips: Dict[str, Deque[Tuple[float, str, str]]] = defaultdict(deque)
        self._known_user_ips: Dict[str, Set[str]] = defaultdict(set)
        self._last_alert_ts: Dict[Tuple[str, str], float] = {}
        self._last_eviction_ts: float = 0.0

    def process_line(self, line: str) -> List[SecurityAlert]:
        self.stats.total_lines += 1
        event = parse_openssh_line(line, year=self.year)
        if event is None:
            self.stats.skipped_lines += 1
            return []

        self.stats.parsed_lines += 1
        return self.process_event(event)

    def process_event(self, event: ParsedAuthEvent) -> List[SecurityAlert]:
        now = event.timestamp
        if event.source_ip:
            self._ip_last_seen[event.source_ip] = now

        if now - self._last_eviction_ts >= self.config.idle_ip_ttl_sec:
            self._evict_idle(now)
            self._last_eviction_ts = now

        alerts: List[SecurityAlert] = []
        if event.event_type == "failed_password":
            alerts.extend(self._handle_failed_password(event))
        elif event.event_type == "invalid_user":
            alerts.extend(self._handle_invalid_user(event))
        elif event.event_type == "accepted":
            alerts.extend(self._handle_accepted(event))
        return alerts

    def _handle_failed_password(self, event: ParsedAuthEvent) -> List[SecurityAlert]:
        alerts: List[SecurityAlert] = []
        now, ip, user = event.timestamp, event.source_ip, event.username

        # Rule 1: Brute force (5+ failed passwords in 60s)
        max_keep = max(self.config.brute_force_window_sec, self.config.break_in_window_sec)
        q_ip = self._ip_failures[ip]
        q_ip.append((now, event.raw_line))
        while q_ip and now - q_ip[0][0] > max_keep:
            q_ip.popleft()

        recent_60 = [ln for ts, ln in q_ip if now - ts <= self.config.brute_force_window_sec]
        if len(recent_60) >= self.config.brute_force_threshold:
            alert = self._emit(
                rule_id="brute_force",
                group_key=ip,
                severity=self.config.brute_force_severity,
                source_ip=ip,
                username=user,
                explanation=f"Brute force attack from {ip}: {len(recent_60)} failed password attempts within {self.config.brute_force_window_sec}s.",
                evidence=recent_60[-self.config.max_evidence_lines :],
                now=now,
            )
            if alert:
                alerts.append(alert)

        if event.is_invalid_user:
            alerts.extend(self._handle_invalid_user(event))

        # Rule 5: Distributed attack (10+ distinct IPs failing on same username in 5 min)
        q_user = self._user_failed_ips[user]
        q_user.append((now, ip, event.raw_line))
        while q_user and now - q_user[0][0] > self.config.distributed_window_sec:
            q_user.popleft()

        distinct_ips = {item_ip for _, item_ip, _ in q_user}
        if len(distinct_ips) >= self.config.distributed_ip_threshold:
            alert = self._emit(
                rule_id="distributed_attack",
                group_key=user,
                severity=self.config.distributed_severity,
                source_ip=f"{len(distinct_ips)} IPs",
                username=user,
                explanation=f"Distributed attack on user '{user}': {len(distinct_ips)} distinct IPs failed authentication within {self.config.distributed_window_sec}s.",
                evidence=[ln for _, _, ln in list(q_user)[-self.config.max_evidence_lines :]],
                now=now,
            )
            if alert:
                alerts.append(alert)

        return alerts

    def _handle_invalid_user(self, event: ParsedAuthEvent) -> List[SecurityAlert]:
        now, ip, user = event.timestamp, event.source_ip, event.username
        q = self._ip_invalid_users[ip]
        q.append((now, user, event.raw_line))
        while q and now - q[0][0] > self.config.user_enum_window_sec:
            q.popleft()

        distinct_users = {u for _, u, _ in q}
        if len(distinct_users) >= self.config.user_enum_threshold:
            alert = self._emit(
                rule_id="user_enumeration",
                group_key=ip,
                severity=self.config.user_enum_severity,
                source_ip=ip,
                username=", ".join(sorted(distinct_users)[:3]),
                explanation=f"User enumeration from {ip}: {len(distinct_users)} distinct invalid usernames probed within {self.config.user_enum_window_sec}s.",
                evidence=[ln for _, _, ln in list(q)[-self.config.max_evidence_lines :]],
                now=now,
            )
            return [alert] if alert else []
        return []

    def _handle_accepted(self, event: ParsedAuthEvent) -> List[SecurityAlert]:
        alerts: List[SecurityAlert] = []
        now, ip, user = event.timestamp, event.source_ip, event.username

        # Rule 3: Successful break-in (5+ prior failures followed by accepted login from same IP within 10 min)
        q_ip = self._ip_failures.get(ip)
        if q_ip:
            prior_failures = [ln for ts, ln in q_ip if 0 <= (now - ts) <= self.config.break_in_window_sec and ts <= now]
            if len(prior_failures) >= self.config.break_in_failures_threshold:
                evidence = prior_failures[-(self.config.max_evidence_lines - 1) :] + [event.raw_line]
                alert = self._emit(
                    rule_id="successful_break_in",
                    group_key=ip,
                    severity=self.config.break_in_severity,
                    source_ip=ip,
                    username=user,
                    explanation=f"Critical break-in: {ip} logged in as '{user}' after {len(prior_failures)} prior failed attempts within {self.config.break_in_window_sec}s.",
                    evidence=evidence,
                    now=now,
                )
                if alert:
                    alerts.append(alert)

        # Rule 4: Root login
        if user == "root":
            alert = self._emit(
                rule_id="root_login",
                group_key=ip,
                severity=self.config.root_login_severity,
                source_ip=ip,
                username="root",
                explanation=f"Direct root login accepted from {ip}.",
                evidence=[event.raw_line],
                now=now,
            )
            if alert:
                alerts.append(alert)

        # Rule 6: New source IP for user
        known_ips = self._known_user_ips[user]
        if ip and ip not in known_ips:
            alert = self._emit(
                rule_id="new_source",
                group_key=f"{user}:{ip}",
                severity=self.config.new_source_severity,
                source_ip=ip,
                username=user,
                explanation=f"New login source: user '{user}' authenticated from previously unseen IP {ip}.",
                evidence=[event.raw_line],
                now=now,
            )
            known_ips.add(ip)
            if alert:
                alerts.append(alert)

        return alerts

    def _emit(
        self,
        rule_id: str,
        group_key: str,
        severity: str,
        source_ip: str,
        username: str,
        explanation: str,
        evidence: List[str],
        now: float,
    ) -> Optional[SecurityAlert]:
        key = (rule_id, group_key)
        last_ts = self._last_alert_ts.get(key)
        if last_ts is not None and (now - last_ts) < self.config.alert_group_window_sec:
            self.stats.alerts_suppressed += 1
            return None

        self._last_alert_ts[key] = now
        self.stats.alerts_emitted += 1
        alert = SecurityAlert(
            rule_id=rule_id,
            severity=severity,
            source_ip=source_ip,
            username=username,
            explanation=explanation,
            fix=PREDEFINED_FIXES[rule_id].replace("<ip>", source_ip).replace("<user>", username),
            evidence_lines=evidence,
            timestamp=now,
        )
        alert = self.risk_classifier.classify(alert)
        if self.on_alert:
            self.on_alert(alert)
        return alert

    def _evict_idle(self, now: float) -> None:
        ttl = self.config.idle_ip_ttl_sec
        stale_ips = [ip for ip, last in self._ip_last_seen.items() if now - last > ttl]
        for ip in stale_ips:
            self._ip_last_seen.pop(ip, None)
            self._ip_failures.pop(ip, None)
            self._ip_invalid_users.pop(ip, None)

        stale_alerts = [k for k, ts in self._last_alert_ts.items() if now - ts > self.config.alert_group_window_sec]
        for k in stale_alerts:
            self._last_alert_ts.pop(k, None)

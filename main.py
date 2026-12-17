import customtkinter as ctk
from src.app.app import LogAnalyserApp


def main() -> None:
    root = ctk.CTk()
    LogAnalyserApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

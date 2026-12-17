import tkinter as tk
from src.app.app import LogAnalyserApp


def main() -> None:
    root = tk.Tk()
    LogAnalyserApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

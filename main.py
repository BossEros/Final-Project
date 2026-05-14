import tkinter as tk

from app import create_application
from services.environment_service import load_environment_file


def main():
    load_environment_file()

    root = tk.Tk()
    root.title("Happy Paws Pet Shop - POS Inventory System")
    root.geometry("1220x760")
    root.minsize(1060, 680)
    create_application(root)
    root.mainloop()


if __name__ == "__main__":
    main()

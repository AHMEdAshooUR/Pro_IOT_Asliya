import customtkinter as ctk
import socket
import threading
from cryptography.fernet import Fernet
import base64
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import time
from tkinter import messagebox

MASTER_PASSWORD = "Team"


def generate_key(password: str):
    salt = b'secure_vault_salt_2026'
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=100000)
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))


cipher_suite = Fernet(generate_key(MASTER_PASSWORD))


class VaultPanel(ctk.CTkFrame):
    def __init__(self, master, role, port, theme_color, **kwargs):
        super().__init__(master, fg_color="#1a1a1a", corner_radius=20, border_width=2, border_color=theme_color,
                         **kwargs)

        self.role = role
        self.port = port
        self.theme_color = theme_color
        self.conn = None
        self.all_messages = []
        self.outbound_count = 0

        if self.role == "Server":
            self.user_name = "Ahmed"
            self.other_name = "Eyad"
        else:
            self.user_name = "Eyad"
            self.other_name = "Ahmed"

        self.label = ctk.CTkLabel(self, text=f"💠 {role.upper()} NODE", font=("Segoe UI", 20, "bold"),
                                  text_color=theme_color)
        self.label.pack(pady=(12, 2))

        self.counter_label = ctk.CTkLabel(self, text=f"⚡ Operations: 0", font=("Consolas", 11), text_color="#00FF41")
        self.counter_label.pack(pady=0)

        self.chat_display = ctk.CTkTextbox(self, width=380, height=280, corner_radius=15,
                                           border_width=1, border_color="#333",
                                           font=("Consolas", 12), fg_color="#050505", text_color="#d1d1d1")
        self.chat_display.pack(pady=10, padx=12)
        self.chat_display.configure(state="disabled")

        self.input_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.input_frame.pack(pady=5, padx=12, fill="x")

        self.msg_entry = ctk.CTkEntry(self.input_frame, placeholder_text="Payload...",
                                      height=38, corner_radius=10, border_color="#444", fg_color="#121212")
        self.msg_entry.pack(side="left", expand=True, fill="x", padx=(0, 5))
        self.msg_entry.bind("<Return>", lambda e: self.send_action())

        self.send_btn = ctk.CTkButton(self.input_frame, text="SEND", font=("Arial", 11, "bold"),
                                      fg_color=theme_color, hover_color="#444", width=60, height=38, corner_radius=10)
        self.send_btn.configure(command=self.send_action)
        self.send_btn.pack(side="right")

        self.vault_access = ctk.CTkFrame(self, fg_color="#111", corner_radius=15, border_width=1, border_color="#222")
        self.vault_access.pack(fill="x", padx=12, pady=(10, 15))

        self.pass_container = ctk.CTkFrame(self.vault_access, fg_color="transparent")
        self.pass_container.pack(pady=8, padx=10)

        self.pass_entry = ctk.CTkEntry(self.pass_container, placeholder_text="Access Key", show="*",
                                       height=32, width=160, border_width=1, border_color="#333", fg_color="#000")
        self.pass_entry.grid(row=0, column=0, padx=(0, 5))

        self.show_pass_btn = ctk.CTkButton(self.pass_container, text="👁", width=32, height=32,
                                           fg_color="#222", hover_color="#333", corner_radius=8,
                                           command=self.toggle_password)
        self.show_pass_btn.grid(row=0, column=1)

        self.unlock_btn = ctk.CTkButton(self.vault_access, text="DECRYPT VAULT 🔓", font=("Arial", 11, "bold"),
                                        height=35, fg_color="#c0392b", hover_color="#e74c3c", corner_radius=10,
                                        command=self.unlock_action)
        self.unlock_btn.pack(pady=(0, 10), padx=12, fill="x")


        threading.Thread(target=self.init_network, daemon=True).start()
        self.update_display()

    def toggle_password(self):
        if self.pass_entry.cget("show") == "*":
            self.pass_entry.configure(show="")
            self.show_pass_btn.configure(text="🔒")
        else:
            self.pass_entry.configure(show="*")
            self.show_pass_btn.configure(text="👁")

    def init_network(self):
        try:
            if self.role == "Server":
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.bind(('127.0.0.1', self.port))
                s.listen(1)
                self.conn, _ = s.accept()
            else:
                while not self.conn:
                    try:
                        self.conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        self.conn.connect(('127.0.0.1', self.port))
                    except:
                        time.sleep(1)

            self.update_display()
            threading.Thread(target=self.listen_loop, daemon=True).start()
        except:
            pass

    def send_action(self):
        msg = self.msg_entry.get()
        if msg and self.conn:
            enc = cipher_suite.encrypt(msg.encode()).decode()
            self.conn.send(enc.encode())
            self.all_messages.append({"sender": self.user_name, "content": enc})
            self.outbound_count += 1
            self.counter_label.configure(text=f"⚡ Operations: {self.outbound_count}")
            self.update_display()
            self.msg_entry.delete(0, 'end')

    def listen_loop(self):
        while True:
            try:
                data = self.conn.recv(2048)
                if not data: break
                self.all_messages.append({"sender": self.other_name, "content": data.decode()})
                self.update_display()
            except:
                break

    def update_display(self, show_real=False):
        self.chat_display.configure(state="normal")
        self.chat_display.delete("1.0", "end")

        welcome_text = f">>> SYSTEM: Welcome {self.user_name}. Ready!!."
        status_text = f">>> SYSTEM: Communication Active. Connected to {self.other_name}." if self.conn else ">>> SYSTEM: Waiting for secure link..."

        self.chat_display.insert("end", f"{welcome_text}\n{status_text}\n", "system")
        self.chat_display.insert("end", "⎯" * 30 + "\n")

        for m in self.all_messages:
            content = m["content"]
            if show_real:
                try:
                    content = cipher_suite.decrypt(content.encode()).decode()
                except:
                    pass

            tag = f" ● [YOU - {self.other_name}]" if m['sender'] == self.user_name else f" ○ [{m['sender']}]"
            self.chat_display.insert("end", f"{tag}\n{content}\n")
            self.chat_display.insert("end", "⎯" * 30 + "\n")

        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

    def unlock_action(self):
        if self.pass_entry.get() == MASTER_PASSWORD:
            self.update_display(show_real=True)
            self.after(5000, lambda: self.update_display(show_real=False))
            self.pass_entry.delete(0, 'end')
        else:
            messagebox.showerror("Security Alert", "Access Denied!")


class SecureDashboard(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Encrypted Communication Network - Team Project_IOT - Ahmed Ayman & Eyad Amir")
        self.geometry("950x820")
        ctk.set_appearance_mode("dark")

        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.pack(pady=15)

        self.top_banner = ctk.CTkLabel(self.header_frame, text="🛡️ Encrypted Communication Network",
                                       font=("Orbitron", 24, "bold"), text_color="#ffffff")
        self.top_banner.pack()

        self.main_container = ctk.CTkFrame(self, fg_color="transparent")
        self.main_container.pack(fill="both", expand=True, padx=10, pady=5)

        self.main_container.grid_columnconfigure(0, weight=1)
        self.main_container.grid_columnconfigure(1, weight=1)

        self.server = VaultPanel(self.main_container, "Server", 12349, "#3498db")
        self.server.grid(row=0, column=0, sticky="nsew", padx=8, pady=5)

        self.client = VaultPanel(self.main_container, "Client", 12349, "#00ced1")
        self.client.grid(row=0, column=1, sticky="nsew", padx=8, pady=5)


if __name__ == "__main__":
    app = SecureDashboard()
    app.mainloop()
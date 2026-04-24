import tkinter as tk
from tkinter import messagebox
import os
import json
import hashlib

USERS_FILE = "users.json"

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

DEFAULT_ADMIN = {
    "admin": {
        "password": hash_password("admin123"),
        "role": "admin",
        "full_name": "Administrator"
    }
}

def load_users():
    if not os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'w') as f:
            json.dump(DEFAULT_ADMIN, f, indent=4)
        return DEFAULT_ADMIN.copy()
    
    with open(USERS_FILE, 'r') as f:
        return json.load(f)

def save_user(username, password, role="user", full_name=""):
    users = load_users()
    users[username] = {
        "password": hash_password(password),
        "role": role,
        "full_name": full_name,
        "created": str(__import__('datetime').datetime.now().date())
    }
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=4)

def verify_user(username, password):
    users = load_users()
    if username in users:
        return users[username]["password"] == hash_password(password)
    return False

def get_user_role(username):
    users = load_users()
    if username in users:
        return users[username].get("role", "user")
    return "user"

def get_user_fullname(username):
    users = load_users()
    if username in users:
        return users[username].get("full_name", username)
    return username


class ModernButton(tk.Canvas):
    def __init__(self, parent, text, command, width=200, height=45, color="#0078D4", hover_color="#106EBE", **kwargs):
        super().__init__(parent, width=width, height=height, bg='#1a1a2e', highlightthickness=0, **kwargs)
        self.command = command
        self.default_color = color
        self.hover_color = hover_color
        self.is_hovered = False
        self.text = text
        
        self.draw_button()
        
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<Button-1>", self.on_click)
    
    def draw_button(self):
        self.delete("all")
        color = self.hover_color if self.is_hovered else self.default_color
        
        self.create_rounded_rect(5, 5, self.winfo_reqwidth()-5, self.winfo_reqheight()-5, 
                                  radius=12, fill=color, outline="")
        
        self.create_text(self.winfo_reqwidth()/2, self.winfo_reqheight()/2, 
                        text=self.text, fill="white", font=("Segoe UI", 12, "bold"))
    
    def create_rounded_rect(self, x1, y1, x2, y2, radius=20, **kwargs):
        points = [
            x1+radius, y1,
            x2-radius, y1,
            x2, y1,
            x2, y2-radius,
            x2-radius, y2,
            x1+radius, y2,
            x1, y2,
            x1, y1+radius
        ]
        return self.create_polygon(points, smooth=True, **kwargs)
    
    def on_enter(self, event):
        self.is_hovered = True
        self.draw_button()
    
    def on_leave(self, event):
        self.is_hovered = False
        self.draw_button()
    
    def on_click(self, event):
        self.command()


class LoginWindow:
    def __init__(self, on_login_success):
        self.on_login_success = on_login_success
        self.users = load_users()
        
        self.root = tk.Tk()
        self.root.title("Face Attendance System - Login")
        self.root.geometry("900x600")
        self.root.resizable(False, False)
        self.root.configure(bg='#1a1a2e')
        
        self.center_window()
        self.create_widgets()
        
        self.root.mainloop()
    
    def center_window(self):
        self.root.update_idletasks()
        width = 900
        height = 600
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_widgets(self):
        left_frame = tk.Frame(self.root, bg='#1a1a2e', width=450, height=600)
        left_frame.pack(side='left', fill='both')
        left_frame.pack_propagate(False)
        
        right_frame = tk.Frame(self.root, bg='#16213e', width=450, height=600)
        right_frame.pack(side='right', fill='both')
        right_frame.pack_propagate(False)
        
        self.create_left_panel(left_frame)
        self.create_right_panel(right_frame)
    
    def create_left_panel(self, parent):
        bg_canvas = tk.Canvas(parent, bg='#1a1a2e', width=450, height=600, highlightthickness=0)
        bg_canvas.pack(fill='both', expand=True)
        
        self.add_gradient(parent)
        
        title_label = tk.Label(parent, text="Face Attendance", font=("Segoe UI", 32, "bold"), 
                               bg='#1a1a2e', fg='white')
        title_label.place(relx=0.5, y=120, anchor='center')
        
        subtitle_label = tk.Label(parent, text="System", font=("Segoe UI", 28, "normal"), 
                                  bg='#1a1a2e', fg='#00d4ff')
        subtitle_label.place(relx=0.5, y=170, anchor='center')
        
        features_frame = tk.Frame(parent, bg='#1a1a2e')
        features_frame.place(relx=0.5, y=280, anchor='center')
        
        features = [
            "Face Recognition Technology",
            "Smart Attendance Tracking", 
            "Real-time Monitoring",
            "Secure & Reliable"
        ]
        
        for i, feature in enumerate(features):
            feature_label = tk.Label(features_frame, text=f"✓  {feature}", 
                                    font=("Segoe UI", 13), bg='#1a1a2e', fg='#a8a8a8',
                                    anchor='w', width=30)
            feature_label.pack(pady=8)
        
        version_label = tk.Label(parent, text="Version 2.0", font=("Segoe UI", 10), 
                                 bg='#1a1a2e', fg='#555555')
        version_label.place(relx=0.5, y=550, anchor='center')
    
    def add_gradient(self, parent):
        canvas = tk.Canvas(parent, width=450, height=600, highlightthickness=0, bg='#1a1a2e')
        canvas.place(x=0, y=0)
        
        for i in range(600):
            r = int(26 + (0 * i / 600))
            g = int(26 + (65 * i / 600))
            b = int(46 + (140 * i / 600))
            color = f'#{r:02x}{g:02x}{b:02x}'
            canvas.create_line(0, i, 450, i, fill=color)
    
    def create_right_panel(self, parent):
        login_card = tk.Frame(parent, bg='#0f3460', width=380, height=480)
        login_card.place(relx=0.5, y=60, anchor='n')
        
        login_label = tk.Label(login_card, text="Welcome Back", 
                               font=("Segoe UI", 26, "bold"), bg='#0f3460', fg='white')
        login_label.place(relx=0.5, y=40, anchor='center')
        
        subtitle = tk.Label(login_card, text="Sign in to continue", 
                           font=("Segoe UI", 12), bg='#0f3460', fg='#888888')
        subtitle.place(relx=0.5, y=80, anchor='center')
        
        username_label = tk.Label(login_card, text="Username", 
                                   font=("Segoe UI", 11), bg='#0f3460', fg='#cccccc')
        username_label.place(x=40, y=130)
        
        self.username_entry = self.create_entry(login_card, "Enter your username", 40, 155, 300)
        
        password_label = tk.Label(login_card, text="Password", 
                                   font=("Segoe UI", 11), bg='#0f3460', fg='#cccccc')
        password_label.place(x=40, y=220)
        
        self.password_entry = self.create_entry(login_card, "Enter your password", 40, 245, 300, show="●")
        self.password_entry.bind('<Return>', lambda e: self.do_login())
        
        self.remember_var = tk.BooleanVar()
        remember_check = tk.Checkbutton(login_card, text="Remember me", 
                                        variable=self.remember_var,
                                        font=("Segoe UI", 10), bg='#0f3460', 
                                        fg='#00d4ff', activebackground='#0f3460',
                                        activeforeground='#00d4ff', selectcolor='#0f3460')
        remember_check.place(x=40, y=295)
        
        forgot_btn = tk.Button(login_card, text="Forgot Password?", 
                              font=("Segoe UI", 9), bg='#0f3460', fg='#00d4ff',
                              bd=0, cursor='hand2', command=self.forgot_password)
        forgot_btn.place(x=210, y=295)
        
        self.login_btn = tk.Button(login_card, text="Sign In", font=("Segoe UI", 13, "bold"),
                                   bg='#0078D4', fg='white', activebackground='#106EBE',
                                   cursor='hand2', width=25, height=2, bd=0,
                                   command=self.do_login)
        self.login_btn.place(x=40, y=350)
        
        divider_frame = tk.Frame(login_card, bg='#0f3460')
        divider_frame.place(x=40, y=410, width=300, height=20)
        
        register_label = tk.Label(login_card, text="Don't have an account?", 
                                  font=("Segoe UI", 10), bg='#0f3460', fg='#888888')
        register_label.place(relx=0.5, y=445, anchor='center')
        
        register_btn = tk.Button(login_card, text="Create Account", 
                                font=("Segoe UI", 10, "bold"), bg='#0f3460',
                                fg='#00d4ff', bd=0, cursor='hand2',
                                command=self.open_register)
        register_btn.place(relx=0.5, y=470, anchor='center')
    
    def create_entry(self, parent, placeholder, x, y, width, show=None):
        entry_frame = tk.Frame(parent, bg='#1a1a2e', bd=0)
        entry_frame.place(x=x, y=y, width=width, height=45)
        
        entry = tk.Entry(entry_frame, font=("Segoe UI", 12), bg='#1a1a2e', fg='white',
                         bd=0, insertbackground='white', insertwidth=2)
        entry.pack(fill='both', padx=15, pady=10)
        
        if show:
            entry.config(show=show)
        
        def on_focus(e):
            entry_frame.config(bg='#2a2a4e', highlightbackground='#0078D4', highlightthickness=2)
            if entry.get() == placeholder:
                entry.delete(0, 'end')
                if show:
                    entry.config(show=show)
                else:
                    entry.config(fg='white')
        
        def on_blur(e):
            entry_frame.config(bg='#1a1a2e', highlightthickness=0)
            if entry.get() == '':
                entry.config(fg='#666666')
                if show:
                    entry.config(show='')
                else:
                    entry.insert(0, placeholder)
        
        entry.insert(0, placeholder)
        entry.config(fg='#666666')
        entry.bind('<FocusIn>', on_focus)
        entry.bind('<FocusOut>', on_blur)
        
        return entry
    
    def do_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        
        if not username or username == "Enter your username":
            messagebox.showerror("Login Failed", "Please enter your username.")
            return
        
        if not password or password == "Enter your password":
            messagebox.showerror("Login Failed", "Please enter your password.")
            return
        
        if verify_user(username, password):
            self.root.destroy()
            self.on_login_success(username, get_user_role(username), get_user_fullname(username))
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")
    
    def forgot_password(self):
        msg = tk.Toplevel(self.root)
        msg.title("Reset Password")
        msg.geometry("350x180")
        msg.configure(bg='#16213e')
        msg.grab_set()
        
        tk.Label(msg, text="Reset Password", font=("Segoe UI", 16, "bold"),
                bg='#16213e', fg='white').pack(pady=15)
        tk.Label(msg, text="Contact your administrator\nto reset your password.", 
                font=("Segoe UI", 11), bg='#16213e', fg='#aaaaaa').pack()
        tk.Button(msg, text="OK", font=("Segoe UI", 11), bg='#0078D4', fg='white',
                 width=15, command=msg.destroy).pack(pady=20)
    
    def open_register(self):
        RegisterWindow(self.root, self)


class RegisterWindow:
    def __init__(self, parent, login_window):
        self.login_window = login_window
        self.window = tk.Toplevel(parent)
        self.window.title("Create Account")
        self.window.geometry("400x450")
        self.window.configure(bg='#16213e')
        self.window.grab_set()
        
        self.center_window()
        self.create_widgets()
    
    def center_window(self):
        self.window.update_idletasks()
        width = 400
        height = 450
        x = (self.window.winfo_screenwidth() // 2) - (width // 2)
        y = (self.window.winfo_screenheight() // 2) - (height // 2)
        self.window.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_widgets(self):
        title = tk.Label(self.window, text="Create New Account", 
                        font=("Segoe UI", 20, "bold"), bg='#16213e', fg='white')
        title.pack(pady=20)
        
        fields = [
            ("Full Name:", "full_name"),
            ("Username:", "username"),
            ("Email:", "email"),
            ("Password:", "password"),
            ("Confirm Password:", "confirm")
        ]
        
        self.entries = {}
        
        for label, key in fields:
            tk.Label(self.window, text=label, font=("Segoe UI", 10), 
                    bg='#16213e', fg='#cccccc').pack(pady=(10, 0))
            
            entry = tk.Entry(self.window, font=("Segoe UI", 11), width=30,
                           bg='#1a1a2e', fg='white', bd=0, insertbackground='white')
            entry.pack(pady=3, ipady=5)
            self.entries[key] = entry
        
        btn_frame = tk.Frame(self.window, bg='#16213e')
        btn_frame.pack(pady=20)
        
        tk.Button(btn_frame, text="Register", font=("Segoe UI", 11, "bold"),
                 bg='#0078D4', fg='white', width=15, height=2, bd=0,
                 cursor='hand2', command=self.do_register).grid(row=0, column=0, padx=5)
        
        tk.Button(btn_frame, text="Cancel", font=("Segoe UI", 11),
                 bg='#16213e', fg='#888888', width=15, height=2, bd=0,
                 cursor='hand2', command=self.window.destroy).grid(row=0, column=1, padx=5)
    
    def do_register(self):
        full_name = self.entries["full_name"].get().strip()
        username = self.entries["username"].get().strip()
        email = self.entries["email"].get().strip()
        password = self.entries["password"].get()
        confirm = self.entries["confirm"].get()
        
        if not all([full_name, username, email, password, confirm]):
            messagebox.showwarning("Error", "All fields are required!")
            return
        
        if password != confirm:
            messagebox.showerror("Error", "Passwords do not match!")
            return
        
        if len(password) < 6:
            messagebox.showerror("Error", "Password must be at least 6 characters!")
            return
        
        users = load_users()
        if username in users:
            messagebox.showerror("Error", "Username already exists!")
            return
        
        save_user(username, password, role="user", full_name=full_name)
        messagebox.showinfo("Success", "Account created successfully!")
        self.window.destroy()


if __name__ == "__main__":
    LoginWindow(lambda u, r, n: print(f"Logged in as {n} ({r})"))

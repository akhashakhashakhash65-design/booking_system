import json
import os
import tkinter as tk
from tkinter import messagebox, simpledialog, filedialog
from tkinter import ttk

BOOKINGS_FILE = os.path.join(os.path.dirname(__file__), "bookings.json")

MOVIES = [
    "The Matrix",
    "Inception",
    "Toy Story",
]
SHOWTIMES = ["10:00", "13:00", "16:00", "19:00"]

ROWS = [chr(i) for i in range(ord('A'), ord('H')+1)]  # A-H (8 rows)
COLS = list(range(1, 13))  # 1-12 (12 cols)


class BookingSystemApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Movie Theater Booking System")
        self.resizable(False, False)

        self.bookings = {}
        self.load_bookings()

        # Current selection
        self.current_movie = tk.StringVar(value=MOVIES[0])
        self.current_show = tk.StringVar(value=SHOWTIMES[0])

        self.selected_seat = None

        self.create_widgets()
        self.refresh_seats()

    def create_widgets(self):
        top_frame = ttk.Frame(self)
        top_frame.grid(row=0, column=0, padx=10, pady=10, sticky="w")

        ttk.Label(top_frame, text="Movie:").grid(row=0, column=0, sticky="w")
        movie_cb = ttk.Combobox(top_frame, values=MOVIES, textvariable=self.current_movie, state="readonly", width=20)
        movie_cb.grid(row=0, column=1, padx=(5, 15))
        movie_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_seats())

        ttk.Label(top_frame, text="Show:").grid(row=0, column=2, sticky="w")
        show_cb = ttk.Combobox(top_frame, values=SHOWTIMES, textvariable=self.current_show, state="readonly", width=8)
        show_cb.grid(row=0, column=3, padx=(5, 15))
        show_cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_seats())

        ttk.Button(top_frame, text="Save", command=self.save_bookings).grid(row=0, column=4, padx=5)
        ttk.Button(top_frame, text="Load", command=self.load_and_refresh).grid(row=0, column=5, padx=5)
        ttk.Button(top_frame, text="Export CSV", command=self.export_csv).grid(row=0, column=6, padx=5)

        # Seats frame
        seats_frame = ttk.LabelFrame(self, text="Seats")
        seats_frame.grid(row=1, column=0, padx=10, pady=(0, 10))

        self.seat_buttons = {}

        # Column headers
        for c_index, c in enumerate(COLS):
            lbl = ttk.Label(seats_frame, text=str(c), width=4, anchor="center")
            lbl.grid(row=0, column=c_index+1)

        # Row headers + seat buttons
        for r_index, r in enumerate(ROWS):
            row_lbl = ttk.Label(seats_frame, text=r, width=4, anchor="center")
            row_lbl.grid(row=r_index+1, column=0)
            for c_index, c in enumerate(COLS):
                seat_id = f"{r}{c}"
                btn = tk.Button(seats_frame, text=seat_id, width=4, relief="raised",
                                command=lambda s=seat_id: self.on_seat_click(s))
                btn.grid(row=r_index+1, column=c_index+1, padx=2, pady=2)
                self.seat_buttons[seat_id] = btn

        # Info frame
        info_frame = ttk.Frame(self)
        info_frame.grid(row=2, column=0, padx=10, pady=(0, 10), sticky="w")

        ttk.Label(info_frame, text="Legend:").grid(row=0, column=0, sticky="w")
        legend_available = tk.Label(info_frame, text="Available", bg="lightgreen", width=10)
        legend_available.grid(row=0, column=1, padx=5)
        legend_booked = tk.Label(info_frame, text="Booked", bg="salmon", width=10)
        legend_booked.grid(row=0, column=2, padx=5)
        legend_selected = tk.Label(info_frame, text="Selected", bg="khaki", width=10)
        legend_selected.grid(row=0, column=3, padx=5)

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status = ttk.Label(self, textvariable=self.status_var, relief="sunken", anchor="w")
        status.grid(row=3, column=0, sticky="we", padx=10, pady=(0, 10))

    def on_seat_click(self, seat_id):
        movie = self.current_movie.get()
        show = self.current_show.get()
        seat_info = self.get_seat_info(movie, show, seat_id)
        if seat_info is None:
            # Available -> prompt to book
            dialog = BookingDialog(self, seat_id)
            self.wait_window(dialog)
            if dialog.result:
                name, phone = dialog.result
                self.book_seat(movie, show, seat_id, name, phone)
                self.status_var.set(f"Booked {seat_id} for {name}")
        else:
            # Already booked: show details and option to cancel
            if messagebox.askyesno("Cancel booking", f"Seat {seat_id} is booked by {seat_info['name']} ({seat_info.get('phone','')}).\nCancel booking?"):
                self.cancel_booking(movie, show, seat_id)
                self.status_var.set(f"Canceled booking for {seat_id}")
        self.refresh_seats()

    def get_seat_info(self, movie, show, seat_id):
        return self.bookings.get(movie, {}).get(show, {}).get(seat_id)

    def book_seat(self, movie, show, seat_id, name, phone):
        self.bookings.setdefault(movie, {}).setdefault(show, {})[seat_id] = {"name": name, "phone": phone}
        self.save_bookings()

    def cancel_booking(self, movie, show, seat_id):
        try:
            del self.bookings[movie][show][seat_id]
            # Clean empty dicts
            if not self.bookings[movie][show]:
                del self.bookings[movie][show]
            if not self.bookings[movie]:
                del self.bookings[movie]
            self.save_bookings()
        except Exception as e:
            messagebox.showerror("Error", f"Could not cancel booking: {e}")

    def refresh_seats(self):
        movie = self.current_movie.get()
        show = self.current_show.get()
        for seat_id, btn in self.seat_buttons.items():
            if self.get_seat_info(movie, show, seat_id) is None:
                btn.config(bg="lightgreen", state="normal")
            else:
                btn.config(bg="salmon", state="normal")

    def load_bookings(self):
        if not os.path.exists(BOOKINGS_FILE):
            self.bookings = {}
            return
        try:
            with open(BOOKINGS_FILE, "r", encoding="utf-8") as f:
                self.bookings = json.load(f)
        except Exception:
            # ignore malformed files
            self.bookings = {}

    def save_bookings(self):
        try:
            with open(BOOKINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.bookings, f, indent=2)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save bookings: {e}")

    def load_and_refresh(self):
        self.load_bookings()
        self.refresh_seats()
        self.status_var.set("Bookings loaded")

    def export_csv(self):
        # Export current movie+show bookings to CSV
        movie = self.current_movie.get()
        show = self.current_show.get()
        bookings = self.bookings.get(movie, {}).get(show, {})
        if not bookings:
            messagebox.showinfo("No bookings", "There are no bookings for this movie/show.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write("seat,name,phone\n")
                for seat, info in sorted(bookings.items()):
                    f.write(f"{seat},{info.get('name','')},{info.get('phone','')}\n")
            messagebox.showinfo("Exported", f"Exported {len(bookings)} bookings to {path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export CSV: {e}")


class BookingDialog(tk.Toplevel):
    def __init__(self, parent, seat_id):
        super().__init__(parent)
        self.title(f"Book {seat_id}")
        self.resizable(False, False)
        self.result = None

        ttk.Label(self, text=f"Seat: {seat_id}").grid(row=0, column=0, columnspan=2, padx=10, pady=(10, 5))
        ttk.Label(self, text="Name:").grid(row=1, column=0, sticky="e", padx=5)
        self.name_entry = ttk.Entry(self, width=30)
        self.name_entry.grid(row=1, column=1, padx=5, pady=2)

        ttk.Label(self, text="Phone / Email:").grid(row=2, column=0, sticky="e", padx=5)
        self.phone_entry = ttk.Entry(self, width=30)
        self.phone_entry.grid(row=2, column=1, padx=5, pady=2)

        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=3, column=0, columnspan=2, pady=10)
        ttk.Button(btn_frame, text="Book", command=self.on_book).grid(row=0, column=0, padx=5)
        ttk.Button(btn_frame, text="Cancel", command=self.destroy).grid(row=0, column=1, padx=5)

        self.name_entry.focus()

    def on_book(self):
        name = self.name_entry.get().strip()
        phone = self.phone_entry.get().strip()
        if not name:
            messagebox.showwarning("Missing name", "Please enter a name for the booking.")
            return
        self.result = (name, phone)
        self.destroy()


if __name__ == "__main__":
    app = BookingSystemApp()
    app.mainloop()

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time

try:
    import serial
    import serial.tools.list_ports
    SERIAL_AVAILABLE = True
except ImportError:
    SERIAL_AVAILABLE = False


class TermostatoGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Termostato Embedded - Supervisione Seriale")
        self.root.geometry("460x360")
        self.root.resizable(False, False)

        self.ser = None
        self.running = False
        self.thread = None

        self._build_ui()
        self._refresh_ports()

    def _build_ui(self):
        pad = {"padx": 10, "pady": 6}

        # Sezione connessione seriale
        conn_frame = ttk.LabelFrame(self.root, text="Connessione Seriale (9600 bps)")
        conn_frame.pack(fill="x", **pad)

        ttk.Label(conn_frame, text="Porta:").grid(row=0, column=0, padx=6, pady=6)
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(conn_frame, textvariable=self.port_var, width=16, state="readonly")
        self.port_combo.grid(row=0, column=1, padx=6, pady=6)

        ttk.Button(conn_frame, text="Aggiorna", command=self._refresh_ports).grid(row=0, column=2, padx=4)
        self.btn_conn = ttk.Button(conn_frame, text="Connetti", command=self._toggle_connection)
        self.btn_conn.grid(row=0, column=3, padx=6)

        # Sezione telemetria
        data_frame = ttk.LabelFrame(self.root, text="Telemetria in Tempo Reale")
        data_frame.pack(fill="x", **pad)

        self.temp_var = tk.StringVar(value="-- °C")
        self.hum_var = tk.StringVar(value="-- %")
        self.soglia_var = tk.StringVar(value="25.0 °C")
        self.stato_var = tk.StringVar(value="OFF")

        ttk.Label(data_frame, text="Temperatura:").grid(row=0, column=0, sticky="w", padx=10, pady=5)
        ttk.Label(data_frame, textvariable=self.temp_var, font=("Segoe UI", 11, "bold")).grid(row=0, column=1, sticky="w")

        ttk.Label(data_frame, text="Umidità:").grid(row=1, column=0, sticky="w", padx=10, pady=5)
        ttk.Label(data_frame, textvariable=self.hum_var, font=("Segoe UI", 11, "bold")).grid(row=1, column=1, sticky="w")

        ttk.Label(data_frame, text="Soglia Attiva:").grid(row=2, column=0, sticky="w", padx=10, pady=5)
        ttk.Label(data_frame, textvariable=self.soglia_var, font=("Segoe UI", 11, "bold")).grid(row=2, column=1, sticky="w")

        ttk.Label(data_frame, text="Stato Attuatore:").grid(row=3, column=0, sticky="w", padx=10, pady=5)
        self.lbl_stato = ttk.Label(data_frame, textvariable=self.stato_var, font=("Segoe UI", 11, "bold"), foreground="red")
        self.lbl_stato.grid(row=3, column=1, sticky="w")

        # Sezione impostazione soglia
        cmd_frame = ttk.LabelFrame(self.root, text="Imposta Nuova Soglia")
        cmd_frame.pack(fill="x", **pad)

        ttk.Label(cmd_frame, text="Nuova soglia (°C):").grid(row=0, column=0, padx=10, pady=8)
        self.new_soglia_var = tk.StringVar(value="25.0")
        ttk.Entry(cmd_frame, textvariable=self.new_soglia_var, width=10).grid(row=0, column=1, padx=6)
        ttk.Button(cmd_frame, text="Invia Comando", command=self._send_threshold).grid(row=0, column=2, padx=10)

        # Barra di stato
        self.status_var = tk.StringVar(value="Disconnesso")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief="sunken", anchor="w")
        status_bar.pack(fill="x", side="bottom", padx=10, pady=6)

    def _refresh_ports(self):
        if SERIAL_AVAILABLE:
            ports = [p.device for p in serial.tools.list_ports.comports()]
        else:
            ports = []
        self.port_combo["values"] = ports
        if ports:
            self.port_combo.current(0)

    def _toggle_connection(self):
        if not SERIAL_AVAILABLE:
            messagebox.showwarning("Libreria mancante", "Installa pyserial con: pip install pyserial")
            return

        if self.running:
            self.running = False
            if self.ser and self.ser.is_open:
                self.ser.close()
            self.btn_conn.config(text="Connetti")
            self.status_var.set("Disconnesso")
        else:
            port = self.port_var.get()
            if not port:
                messagebox.showerror("Errore", "Seleziona una porta seriale valida.")
                return
            try:
                self.ser = serial.Serial(port, 9600, timeout=1)
                time.sleep(2)
                self.running = True
                self.thread = threading.Thread(target=self._read_serial, daemon=True)
                self.thread.start()
                self.btn_conn.config(text="Disconnetti")
                self.status_var.set(f"Connesso a {port} (9600 bps)")
            except Exception as e:
                messagebox.showerror("Errore connessione", str(e))

    def _read_serial(self):
        while self.running and self.ser and self.ser.is_open:
            try:
                line = self.ser.readline().decode("utf-8", errors="ignore").strip()
                if not line:
                    continue
                if line.startswith("ERR"):
                    self.root.after(0, self.status_var.set, f"Errore sensore: {line}")
                    continue
                parts = line.split(",")
                if len(parts) == 4:
                    t, h, s, st = parts
                    self.root.after(0, self._update_values, t, h, s, st)
            except Exception:
                break

    def _update_values(self, t, h, s, st):
        self.temp_var.set(f"{t} °C")
        self.hum_var.set(f"{h} %")
        self.soglia_var.set(f"{s} °C")
        if st == "1":
            self.stato_var.set("ON")
            self.lbl_stato.config(foreground="green")
        else:
            self.stato_var.set("OFF")
            self.lbl_stato.config(foreground="red")

    def _send_threshold(self):
        val_str = self.new_soglia_var.get().replace(",", ".").strip()
        try:
            val = float(val_str)
            if not (0.0 < val < 50.0):
                raise ValueError
        except ValueError:
            messagebox.showerror("Valore non valido", "Inserisci un numero tra 0.0 e 50.0 °C.")
            return

        if self.running and self.ser and self.ser.is_open:
            cmd = f"SET:{val:.1f}\n"
            self.ser.write(cmd.encode("utf-8"))
            self.status_var.set(f"Inviato: {cmd.strip()}")
        else:
            self.status_var.set("Non connesso: apri prima la porta seriale.")


if __name__ == "__main__":
    root = tk.Tk()
    app = TermostatoGUI(root)
    root.mainloop()
"""GTK/AppIndicator tray UI."""
from __future__ import annotations
from pathlib import Path
import shutil
import signal
import gi
gi.require_version("Gtk", "3.0"); gi.require_version("AyatanaAppIndicator3", "0.1")
from gi.repository import AyatanaAppIndicator3 as AppIndicator
from gi.repository import GLib, Gtk
from settings import Settings
from vpn import VPNManager, VPNStatus

ROOT = Path(__file__).resolve().parent.parent; ICONS = ROOT / "icons"
class TrayApp:
    def __init__(self):
        self.settings = Settings(); self.manager = VPNManager(self._status, self._log); self.logs = []
        self.indicator = AppIndicator.Indicator.new("vpn-connect", str(ICONS / "vpn-disconnected.svg"), AppIndicator.IndicatorCategory.APPLICATION_STATUS); self.indicator.set_status(AppIndicator.IndicatorStatus.ACTIVE)
        self._quitting = False
        signal.signal(signal.SIGTERM, self._on_signal); signal.signal(signal.SIGINT, self._on_signal)
        self.window = self._build_window(); self._set_menu(); self._apply_status(self.manager.status); GLib.timeout_add(1000, self._tick)
    def _build_window(self):
        window = Gtk.Window(title="VPN Connect"); window.set_default_size(390, 290); window.set_border_width(18); window.connect("delete-event", lambda *_: window.hide() or True)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12); window.add(box); self.title = Gtk.Label(label="VPN Connect", xalign=0); self.status_label = Gtk.Label(xalign=0); self.gateway = Gtk.Entry(placeholder_text="gateway.exemplo.com"); self.gateway.set_text(self.settings.gateway)
        box.pack_start(self.title, False, False, 0); box.pack_start(self.status_label, False, False, 0); box.pack_start(Gtk.Label(label="Gateway", xalign=0), False, False, 0); box.pack_start(self.gateway, False, False, 0)
        buttons = Gtk.Box(spacing=8)
        self.connect_button = Gtk.Button(label="Conectar"); self.connect_button.connect("clicked", self._connect); buttons.pack_start(self.connect_button, True, True, 0)
        self.disconnect_button = Gtk.Button(label="Desconectar"); self.disconnect_button.connect("clicked", self._disconnect); buttons.pack_start(self.disconnect_button, True, True, 0)
        self.reconnect_button = Gtk.Button(label="Reconectar"); self.reconnect_button.connect("clicked", self._reconnect); buttons.pack_start(self.reconnect_button, True, True, 0)
        box.pack_start(buttons, False, False, 0); self.autostart = Gtk.CheckButton(label="Iniciar automaticamente"); self.autostart.set_active(self.settings.autostart); self.autostart.connect("toggled", self._save); box.pack_start(self.autostart, False, False, 0)
        self.log_view = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR); scroll = Gtk.ScrolledWindow(); scroll.set_min_content_height(100); scroll.add(self.log_view); box.pack_start(scroll, True, True, 0)
        clear_logs = Gtk.Button(label="Limpar logs"); clear_logs.connect("clicked", self._clear_logs); box.pack_start(clear_logs, False, False, 0)
        window.show_all(); window.hide(); return window
    def _set_menu(self):
        menu = Gtk.Menu(); self.item_status = Gtk.MenuItem(label="VPN desconectada"); self.item_status.set_sensitive(False); menu.append(self.item_status)
        item = Gtk.MenuItem(label="Abrir VPN Connect"); item.connect("activate", self._show); menu.append(item)
        self.menu_connect = Gtk.MenuItem(label="Conectar"); self.menu_connect.connect("activate", self._connect); menu.append(self.menu_connect)
        self.menu_disconnect = Gtk.MenuItem(label="Desconectar"); self.menu_disconnect.connect("activate", self._disconnect); menu.append(self.menu_disconnect)
        self.menu_reconnect = Gtk.MenuItem(label="Reconectar"); self.menu_reconnect.connect("activate", self._reconnect); menu.append(self.menu_reconnect)
        menu.append(Gtk.SeparatorMenuItem()); quit_item = Gtk.MenuItem(label="Sair"); quit_item.connect("activate", self._quit); menu.append(quit_item); menu.show_all(); self.indicator.set_menu(menu)
    def _show(self, *_): self.window.show_all(); self.window.present()
    def _save(self, *_):
        self.settings.gateway = self.gateway.get_text().strip(); self.settings.autostart = self.autostart.get_active(); self.settings.save()
        autostart_dir = Path.home() / ".config" / "autostart"; desktop = autostart_dir / "vpn-connect.desktop"
        if self.settings.autostart:
            autostart_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
            source = ROOT / "vpn-connect.desktop"
            if source.is_file(): desktop.write_text(source.read_text(encoding="utf-8").replace("__INSTALL_DIR__", str(ROOT)), encoding="utf-8")
        elif desktop.exists(): desktop.unlink()
    def _connect(self, *_):
        self._save()
        try: self.manager.connect(self.settings.gateway)
        except (ValueError, RuntimeError, OSError) as exc: self._notify("VPN Connect", str(exc))
    def _disconnect(self, *_): self.manager.disconnect()
    def _reconnect(self, *_):
        self._save()
        try: self.manager.reconnect(self.settings.gateway)
        except (ValueError, RuntimeError, OSError) as exc: self._notify("VPN Connect", str(exc))
    def _status(self, status: VPNStatus): GLib.idle_add(self._apply_status, status)
    def _apply_status(self, status: VPNStatus):
        names = {"disconnected": ("Desconectada", "vpn-disconnected.svg"), "connecting": ("Conectando…", "vpn-connecting.svg"), "disconnecting": ("Desconectando…", "vpn-connecting.svg"), "connected": ("Conectada", "vpn-connected.svg"), "error": ("Erro", "vpn-error.svg")}; label, icon = names.get(status.state, (status.state, "vpn-error.svg")); self.item_status.set_label(f"VPN: {label}"); details = f"VPN: {label}"
        if status.ip: details += f"  •  IP {status.ip}"
        if status.state == "connected": details += f"  •  {status.duration // 60:02d}:{status.duration % 60:02d}"
        if status.message: details += f"\n{status.message}"
        self.status_label.set_text(details); self.indicator.set_icon_full(str(ICONS / icon), "VPN Connect")
        is_connected = status.state == "connected"
        is_disconnected = status.state in ("disconnected", "error")
        self.connect_button.set_sensitive(is_disconnected); self.disconnect_button.set_sensitive(is_connected or status.state == "connecting"); self.reconnect_button.set_sensitive(is_connected)
        self.menu_connect.set_sensitive(is_disconnected); self.menu_disconnect.set_sensitive(is_connected or status.state == "connecting"); self.menu_reconnect.set_sensitive(is_connected)
        if status.message and status.state in ("connected", "error"): self._notify("VPN Connect", status.message)
        return False
    def _log(self, line): GLib.idle_add(self._append_log, line)
    def _append_log(self, line):
        self.logs.append(line); self.logs = self.logs[-200:]; self.log_view.get_buffer().set_text("\n".join(self.logs)); return False
    def _clear_logs(self, *_):
        self.logs.clear(); self.log_view.get_buffer().set_text("")
    def _tick(self):
        if self.manager.status.state == "connected": self._apply_status(self.manager.status)
        return True
    def _notify(self, title, body):
        try:
            from gi.repository import Notify
            Notify.init("VPN Connect"); Notify.Notification.new(title, body).show()
        except Exception: pass
    def _quit(self, *_):
        if self._quitting: return
        self._quitting = True
        self.manager.disconnect(wait=True)
        Gtk.main_quit()
    def _on_signal(self, *_):
        GLib.idle_add(self._quit)
    def run(self): Gtk.main()


"""OpenConnect process management. No credentials are handled here."""
from __future__ import annotations
import os
import re
import signal
import subprocess
import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

IP_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
SECRET_RE = re.compile(r"(?i)(password|passwd|token|cookie|samlresponse|magic-cookie)=\S+")

def sanitize_log(line: str) -> str:
    return IP_RE.sub(lambda m: m.group(0), SECRET_RE.sub(r"\1=[redacted]", line)).strip()

@dataclass
class VPNStatus:
    state: str = "disconnected"
    ip: str = ""
    started_at: Optional[float] = None
    message: str = ""
    @property
    def duration(self) -> int:
        return max(0, int(time.time() - self.started_at)) if self.started_at else 0

class VPNManager:
    def __init__(self, on_status: Optional[Callable[[VPNStatus], None]] = None, on_log: Optional[Callable[[str], None]] = None):
        self.on_status = on_status or (lambda status: None); self.on_log = on_log or (lambda line: None)
        self.status = VPNStatus(); self._process = None; self._thread = None; self._lock = threading.Lock(); self._disconnect_requested = False; self._gateway = ""; self._existing_openconnect = set()
    @property
    def active(self): return self._process is not None and self._process.poll() is None
    def connect(self, gateway: str) -> None:
        gateway = gateway.strip()
        if not gateway: raise ValueError("Informe o endereço do gateway.")
        if self.active: raise RuntimeError("Já existe uma conexão gerenciada ativa.")
        self._disconnect_requested = False
        self._gateway = gateway; self._existing_openconnect = self._openconnect_pids(gateway)
        self._set_status("connecting", message="Aguardando autenticação…")
        try:
            process = subprocess.Popen(["gp-saml-gui", "-g", gateway, "-P"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", start_new_session=True)
        except OSError as exc:
            self._set_status("error", message=f"Não foi possível iniciar a VPN: {exc}"); raise
        with self._lock: self._process = process
        self._thread = threading.Thread(target=self._watch, args=(process,), daemon=True); self._thread.start()
    def disconnect(self, wait: bool = False) -> None:
        with self._lock: process = self._process
        self._disconnect_requested = True
        if process and process.poll() is None:
            try: os.killpg(process.pid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError): pass
        self._set_status("disconnecting", message="Aguardando encerramento da VPN…")
        cleanup = lambda: self._finish_disconnect(process)
        if wait: cleanup()
        else: threading.Thread(target=cleanup, daemon=True).start()
    def reconnect(self, gateway: str) -> None:
        self.disconnect(); deadline = time.monotonic() + 5
        while self.active and time.monotonic() < deadline: time.sleep(0.1)
        self.connect(gateway)
    def _watch(self, process) -> None:
        assert process.stdout is not None
        for raw in process.stdout:
            line = sanitize_log(raw)
            if line: self.on_log(line)
            connected_marker = ("Connected" in line or "assigned" in line.lower() or "vhost-net" in line or "ESP session established" in line)
            if connected_marker and not self._disconnect_requested:
                self._set_status("connected", ip=self._find_ip(line) or self._tunnel_ip(), started_at=self.status.started_at or time.time())
        code = process.wait()
        with self._lock:
            if self._process is process: self._process = None
        if code == 0 and not self._disconnect_requested: self._set_status("disconnected", message="VPN desconectada.")
        elif self.status.state not in ("disconnecting", "disconnected"): self._set_status("error", message=f"A conexão terminou com código {code}.")
    def _find_ip(self, text):
        ips = IP_RE.findall(text); return next((ip for ip in ips if not ip.startswith(("127.", "10.", "192.168."))), ips[0] if ips else "")
    def _ensure_stopped(self, process):
        if not process: return
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            try: os.killpg(process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError): pass
    def _openconnect_pids(self, gateway):
        found = set()
        try:
            for entry in os.listdir("/proc"):
                if not entry.isdigit(): continue
                try:
                    state = open(f"/proc/{entry}/stat", "r", encoding="ascii").read().split()[2]
                    data = open(f"/proc/{entry}/cmdline", "rb").read().decode(errors="ignore").replace("\x00", " ")
                    if state != "Z" and "openconnect" in data and gateway in data: found.add(int(entry))
                except (OSError, ValueError): pass
        except OSError: pass
        return found
    def _stop_openconnect(self, gateway, existing):
        if not gateway: return
        helper = "/usr/local/libexec/vpn-connect-stop"
        pids = self._openconnect_pids(gateway) - existing
        if not pids:
            self.on_log("Desconexão: nenhum processo OpenConnect novo foi localizado.")
            return
        self.on_log("Desconexão: processos OpenConnect localizados: " + ", ".join(map(str, sorted(pids))))
        if not os.path.exists(helper):
            self.on_log("ERRO: encerrador privilegiado não instalado em /usr/local/libexec/vpn-connect-stop.")
            return
        for pid in pids:
            try:
                result = subprocess.run(["/usr/bin/pkexec", "--disable-internal-agent", helper, str(pid), gateway], timeout=8, text=True, capture_output=True, check=False)
                if result.returncode == 0:
                    self.on_log(f"Processo OpenConnect {pid} encerrado pelo PolicyKit.")
                else:
                    detail = (result.stderr or result.stdout or "sem detalhes").strip().replace("\n", " ")
                    self.on_log(f"ERRO ao encerrar processo {pid} (código {result.returncode}): {detail[:240]}")
            except (OSError, subprocess.SubprocessError) as exc:
                self.on_log(f"ERRO ao chamar encerrador para {pid}: {exc}")
    def _finish_disconnect(self, process):
        self._stop_openconnect(self._gateway, set(self._existing_openconnect))
        self._ensure_stopped(process)
        # A pkexec child can outlive the gp-saml-gui process. Give the helper
        # another chance and verify that no matching OpenConnect remains.
        remaining = self._openconnect_pids(self._gateway) - self._existing_openconnect
        if remaining:
            self.on_log("Ainda há processos OpenConnect após a primeira tentativa; repetindo encerramento.")
            self._stop_openconnect(self._gateway, set(self._existing_openconnect))
        remaining = self._openconnect_pids(self._gateway) - self._existing_openconnect
        if not remaining:
            self.on_log("VPN encerrada: nenhum processo OpenConnect gerenciado permanece.")
            self._set_status("disconnected", message="VPN desconectada.")
        else:
            self.on_log("ERRO: processo(s) OpenConnect ainda ativo(s): " + ", ".join(map(str, sorted(remaining))))
            self._set_status("error", message="Não foi possível confirmar a desconexão da VPN.")
    def _tunnel_ip(self):
        try:
            output = subprocess.check_output(["ip", "-4", "-o", "addr", "show"], text=True, stderr=subprocess.DEVNULL)
            for line in output.splitlines():
                fields = line.split()
                if len(fields) > 3 and fields[1].startswith(("tun", "vpn", "ppp")):
                    return fields[3].split("/")[0]
        except (OSError, subprocess.SubprocessError):
            pass
        return ""
    def _set_status(self, state, ip="", started_at=None, message=""):
        if state == "connected" and not started_at: started_at = self.status.started_at or time.time()
        if state in ("disconnected", "error") and not ip: ip = self.status.ip if state == "error" else ""
        self.status = VPNStatus(state, ip, started_at if state != "disconnected" else None, message); self.on_status(self.status)


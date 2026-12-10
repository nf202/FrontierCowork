"""Trusted parent process observation; never consumes submission receipts/stdout.

The fixed verifier image supplies the executable identity. Descendants may use
Python helpers or shell wrappers; only /proc/PID/exe identity establishes Office.
"""
from pathlib import Path
import os,time,hashlib
OFFICE=Path('/usr/lib/libreoffice/program/soffice.bin')
class OfficeObserver:
    def __init__(self,pid):
        self.seen_executables={};self.root=pid;self.known={pid};self.records={};self.errors=[]
        st=OFFICE.stat();self.identity=(st.st_dev,st.st_ino)
        self.expected_sha256=hashlib.sha256(OFFICE.read_bytes()).hexdigest()
    def sample(self):
        queue=list(self.known);seen=set()
        while queue:
            pid=queue.pop()
            if pid in seen:continue
            seen.add(pid)
            try:
                children=[]
                for task in Path(f'/proc/{pid}/task').iterdir():
                    try:children.extend((task/'children').read_text().split())
                    except FileNotFoundError:pass
                for child in map(int,children):
                    self.known.add(child);queue.append(child)
                exe=Path(f'/proc/{pid}/exe');st=exe.stat()
                self.seen_executables[pid]={'path':str(exe.readlink()),'device':st.st_dev,'inode':st.st_ino}
                if (st.st_dev,st.st_ino)==self.identity:
                    stat=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()
                    key=(pid,stat[19])
                    self.records[key]={'pid':pid,'start_ticks':stat[19],'executable':str(exe.readlink()),'sha256':self.expected_sha256,'identity':'device_inode_of_fixed_image_executable','observed_monotonic':time.monotonic()}
            except (FileNotFoundError,ProcessLookupError):pass
            except PermissionError as ex:self.errors.append(str(ex)) if str(ex) not in self.errors else None
    def result(self):
        return {'method':'trusted_parent_proc_descendants','root_pid':self.root,'known_pids':sorted(self.known),'seen_executables':self.seen_executables,'expected_identity':self.identity,'office_commands':list(self.records.values()),'errors':self.errors,'expected_executable_sha256':self.expected_sha256}

"""Small bridge for an existing flasher. No serial port is opened here."""
from pathlib import Path
import time, json, os
STATUS=Path(__file__).with_name('activity.json')

def report(port,state):
    if state not in ('busy','ok','error'): raise ValueError(state)
    temp=STATUS.with_suffix('.'+str(os.getpid())+'.tmp')
    temp.write_text(json.dumps(dict(port=port,state=state,at=time.time())))
    temp.replace(STATUS)

def activity(port,present):
    try:
        job=json.loads(STATUS.read_text())
        if job['port']==port and job['state'] in ('busy','ok','error') and 0<=time.time()-job['at']<6:
            return job['state']
    except (OSError,ValueError,TypeError,KeyError): pass
    return 'online' if present else 'offline'

class Hardware:
    def __init__(self):
        self.ports={}
        self.last=-10
        self.ids={}
    def scan(self):
        from serial.tools.list_ports import comports
        return {p.device:(p.description,p.hwid,p.serial_number,p.location) for p in comports()}
    def same_port(self,port):
        try:return port in self.ids and self.ids[port]==self.scan().get(port)
        except (OSError,ImportError):return False
    def poll(self,t,port):
        if t-self.last>.8:
            try:self.ids=self.scan()
            except (OSError,ImportError):self.ids={}
            self.ports={k:v[0] for k,v in self.ids.items()}
            self.last=t
        return activity(port,port in self.ports) if port else 'offline'

if __name__=='__main__':
    import sys
    report(*sys.argv[1:])

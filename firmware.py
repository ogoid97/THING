"""One local ESP binary per job. Never execute the imported binary on the PC."""
import re,sys,subprocess,hashlib,threading,queue,tempfile
from pathlib import Path
CHIPS={'esp32c5':23,'esp32s3':9,'esp32c3':5,'esp32':0}
def plan(data,port,chip,address):
    if not re.fullmatch(r'(?:COM[1-9][0-9]*|/dev/tty(?:ACM|USB|S|AMA)[0-9]+)',port): raise ValueError('Choose a detected serial port')
    if chip not in CHIPS: raise ValueError('Choose a target chip')
    if not re.fullmatch('0[xX][0-9a-fA-F]+',address): raise ValueError('Enter the documented hexadecimal offset, including 0x')
    off=int(address,16)
    if off%4096 or off+len(data)>32*1024*1024: raise ValueError('Check sector alignment and flash range')
    if len(data)<32 or data[0]!=0xe9 or not 1<=data[1]<=16:
        raise ValueError('Expected an ESP image beginning at its header. Padded bundles and data partitions are unsupported.')
    if int.from_bytes(data[12:14],'little')!=CHIPS[chip]: raise ValueError('Image header does not match target chip')
    return [sys.executable,'-u','-m','esptool','--chip',chip,'--port',port,'write-flash',hex(off)],hashlib.sha256(data).hexdigest()

class Job:
    def __init__(self):
        self.events=queue.Queue()
        self.active=False
        self.status='Idle'
    def start(self,args,data):
        if self.active: raise RuntimeError('Already writing')
        self.active=True
        self.status='Connecting'
        threading.Thread(target=self.worker,args=(args,data),daemon=False).start()
    def worker(self,args,data):
        code=-1
        try:
            with tempfile.TemporaryDirectory() as tmp:
                image=Path(tmp)/'firmware.bin'
                image.write_bytes(data)
                with subprocess.Popen(args+[str(image)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                        text=True,errors='replace',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as run:
                    for line in run.stdout:
                        if line.strip(): self.events.put(line.strip())
                    code=run.wait()
        except Exception as e: self.events.put(str(e))
        finally: self.events.put(code)

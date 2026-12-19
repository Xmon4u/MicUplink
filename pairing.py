import ipaddress, secrets, socket, time, threading, queue, re
import qrcode
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def interfaces(preferred):
    addresses = socket.gethostbyname_ex(socket.gethostname())[2]
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
            s.connect((preferred or '192.168.0.1',38462))
            addresses.insert(0,s.getsockname()[0])
    except OSError:
        pass
    return [a for a in dict.fromkeys(addresses) if any(ipaddress.ip_address(a) in ipaddress.ip_network(n)
            for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))]

class Invite:
    def __init__(self,host):
        self.done=threading.Event()
        self.result=queue.Queue()
        self.end=time.monotonic()+120
        self.sock=socket.socket()
        self.sock.bind((host,0))
        self.sock.listen(2)
        self.sock.settimeout(.3)
        import base64
        self.key=secrets.token_bytes(32)
        token=base64.urlsafe_b64encode(self.key).decode().rstrip('=')
        self.payload=f'MU1|{host}|{self.sock.getsockname()[1]}|{token}'
        threading.Thread(target=self.listen,daemon=True).start()

    def image(self,width):
        qr=qrcode.QRCode(box_size=1,border=4)
        qr.add_data(self.payload)
        im=qr.make_image().convert('RGB')
        size=im.width*max(1,width//im.width)
        return im.resize((size,size),0)

    def listen(self):
        with self.sock:
            while not self.done.is_set() and time.monotonic()<self.end:
                try:
                    c,(addr,_)=self.sock.accept()
                    with c:
                        c.settimeout(1)
                        buf=bytearray()
                        while len(buf)<44:
                            chunk=c.recv(44-len(buf))
                            if not chunk:break
                            buf.extend(chunk)
                        raw=bytes(buf)
                        code=AESGCM(self.key).decrypt(raw[:12],raw[12:],None).decode('ascii')
                        if not re.fullmatch('[A-Z2-9]{16}',code):continue
                        if self.done.is_set() or time.monotonic()>=self.end:return
                        c.sendall(b'\x01')
                        self.result.put((addr,code))
                        return
                except (OSError,ValueError):
                    continue
                except InvalidTag:
                    continue

from cryptography.exceptions import InvalidTag

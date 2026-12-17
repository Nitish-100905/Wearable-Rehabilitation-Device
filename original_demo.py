from contextlib import closing
import ipaddress,os,sys,subprocess,sqlite3,hashlib,io
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server,WSGIServer,WSGIRequestHandler
from pathlib import Path
os.chdir(Path(__file__).parent)
os.environ['PIPER_EXE']=r'D:\piper\piper.exe'
os.environ['PIPER_VOICE']=r'D:\piper\voices\en_US-amy-medium.onnx'
os.environ.pop('GEMMA_MODEL',None)
import app
class Server(WSGIServer):
    request_queue_size=64
class Quiet(WSGIRequestHandler):
    def log_message(self,*args):pass
def set_password(name):
    import getpass,secrets
    while True:
        password=getpass.getpass('New password for '+name+' (at least 10 characters, hidden while typing): ')
        if len(password)<10:
            print('Too short. Please enter at least 10 characters. Press Ctrl+C to cancel.')
            continue
        if password!=getpass.getpass('Repeat password: '):
            print('The entries differ. Try again.')
            continue
        break
    salt=secrets.token_hex(16)
    with closing(sqlite3.connect(app.DB)) as db,db:
        if db.execute("update users set salt=?,hash=? where name=?",(salt,app.key(password,salt),name)).rowcount!=1:
            raise ValueError('Account missing')
        db.execute('delete from tokens where name=?',(name,))
    with closing(sqlite3.connect(app.DB)) as db:
        stored=db.execute('select salt,hash from users where name=?',(name,)).fetchone()
        if not stored or not secrets.compare_digest(app.key(password,stored[0]),stored[1]):
            raise RuntimeError('Could not verify password for '+name)
    print('Password saved and verified for '+name+'. Previous sign-ins for this account were closed.')

def select_patient():
    if not app.DB.is_file():sys.exit('Original database not found.')
    with closing(sqlite3.connect(app.DB)) as db,db:
        accounts=dict(db.execute("select name,exercise from users join focus on name=patient where owner='Clinician' and role='patient'"))
    print('Original simulation history')
    for key in sorted(accounts,key=lambda k:int(k.split()[-1])):print(key,'-',accounts[key])
    name='Patient '+input('Patient number (e.g. 8 for index finger): ').strip()
    if name not in accounts:sys.exit('Unknown patient number.')
    return name

def confirm(question):
    while True:
        answer=input(question+' [yes/no] ').strip().lower()
        if answer in ('y','yes'):return True
        if answer in ('n','no'):return False
        print('Please enter yes or no.')

def run():
    import threading
    global patient,interface
    patient=select_patient()
    for name in [patient,'Clinician']:
        if confirm('Change the existing password for '+name+'?'):
            set_password(name)
    print('Wi-Fi mode uses unencrypted HTTP. Use a trusted private hotspot and simulation data only.')
    wifi=confirm('Enable phone access?')
    laptop=make_server('127.0.0.1',8896,app.application,server_class=Server,handler_class=Quiet)
    print('Laptop: http://127.0.0.1:8896/?patient='+patient.replace(' ','%20'))
    if wifi:
        host=wifi_address()
        mobile=make_server(host,8897,serve,server_class=Server,handler_class=Quiet)
        threading.Thread(target=mobile.serve_forever,daemon=True).start()
        print('Phone: http://'+host+':8897/   Username: '+patient)
        print('Laptop username: Clinician')
    print('Leave this window open during the demo. Press Ctrl+C to stop.')
    try:laptop.serve_forever()
    except KeyboardInterrupt:pass

def wifi_address():
    global interface
    cmd="""Get-NetIPAddress -InterfaceAlias 'Wi-Fi' -AddressFamily IPv4 | Where-Object AddressState -eq Preferred | ForEach-Object { "$($_.IPAddress)/$($_.PrefixLength)" }"""
    addr=subprocess.check_output(['powershell.exe','-NoProfile','-Command',cmd],text=True).strip()
    if not addr:sys.exit('Connect to a trusted Wi-Fi network or hotspot first.')
    interface=ipaddress.ip_interface(addr.splitlines()[0])
    if not interface.ip.is_private:sys.exit('Use a private Wi-Fi address.')
    return str(interface.ip)
def serve(env,start):
    def deny():
        start('403 Forbidden',[('Content-Type','text/plain')])
        return [b'Use the patient account on Wi-Fi. Clinicians sign in on the laptop.']
    host,port,phone=str(interface.ip),8897,True
    if env.get('HTTP_HOST')!=f'{host}:{port}':return deny()
    if phone:
        if ipaddress.ip_address(env['REMOTE_ADDR']) not in interface.network:return deny()
        path=env['PATH_INFO'].strip('/')
        if path in ['new-patient','patient','prescribe']:return deny()
        if path=='login' and env['REQUEST_METHOD']=='POST':
            size=int(env.get('CONTENT_LENGTH') or 0)
            if not 0<size<=65536:return deny()
            raw=env['wsgi.input'].read(size)
            env['wsgi.input']=io.BytesIO(raw)
            submitted=parse_qs(raw.decode()).get('name',[''])[-1].strip().lower()
            if submitted not in (patient.lower(),patient.lower().replace(' ','')):return deny()
        # Keep Wi-Fi and laptop logins in separate cookie namespaces.
        from http.cookies import SimpleCookie
        cookies=SimpleCookie(env.get('HTTP_COOKIE',''))
        raw=cookies['phone_demo'].value if 'phone_demo' in cookies else ''
        env['HTTP_COOKIE']='session='+raw
        if raw:
            with closing(sqlite3.connect(app.DB)) as db,db:
                rec=db.execute('select name from tokens where token=?',(hashlib.sha256(raw.encode()).hexdigest(),)).fetchone()
                if rec and rec[0]!=patient:env['HTTP_COOKIE']=''
    def respond(status,headers):
        if phone:headers=[(k,v.replace('session=','phone_demo=',1) if k=='Set-Cookie' else v) for k,v in headers]
        return start(status,headers)
    return app.application(env,respond)
if __name__=='__main__':run()

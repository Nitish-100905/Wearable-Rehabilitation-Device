import time,re
from html import escape

def stamp(t):
    return time.strftime("%d %b %Y · %H:%M:%S",time.localtime(t))

def labels(db,patient):
    return {sid:stamp(t) for sid,t in db.execute("SELECT id,started FROM sessions WHERE patient=?",(patient,))}

def relabel(text,names):
    text=re.sub(r"Sessions (\d+) and (\d+)",lambda m:names.get(int(m[1]),"an earlier visit")+" and "+names.get(int(m[2]),"another visit"),text)
    return re.sub(r"Session (\d+)",lambda m: names.get(int(m[1]),"an earlier visit"),text)

def change(history,metric):
    if len(history)<2:return ""
    values=[h['span'] for h in reversed(history[:2])]+[metric["measured"]]
    errors=[abs(v-metric["target"])/metric["target"] for v in values]
    steps=[b-a for a,b in zip(errors,errors[1:])]
    if min(steps)>.03:return "Your movement has been farther from the target in two sets in a row. You can ask your clinician to review these sets."
    if max(steps)<-.03:return "Your movement has come closer to the target in two sets in a row."
    return ""

def thread(db,patient,viewer):
    messages=[]
    for sender,created,body in db.execute("SELECT sender,created,body FROM messages WHERE patient=? ORDER BY id",(patient,)):
        mine=sender==viewer
        messages.append(f'<div class="bubble {"mine" if mine else ""}"><small>{"You" if mine else escape(sender)} · {stamp(created)}</small><p>{escape(body)}</p></div>')
    return "".join(messages) or '<p class="muted">No messages yet.</p>'

def pending(db,people):
    return [p for p in people if db.execute('SELECT 1 FROM messages WHERE id=(SELECT max(id) FROM messages WHERE patient=?) AND sender=?',(p,p)).fetchone()]

def panel(db,person,viewer,clinician):
    target=escape(person) if clinician else "your clinician"
    action='<button type="button" class="revise">Update prescription</button>' if clinician else ""
    return f'''<details id="messages" class="messages"><summary>Messages with {target} <span class="badge"></span></summary>
    <div class="thread" aria-live="polite">{thread(db,person,viewer)}</div>
    <form method="post" action="/message"><input type="hidden" name="patient" value="{escape(person)}">
    <label>{"Reply to "+target if clinician else "Ask your clinician"}<textarea name="body" required maxlength="1500" rows="3" placeholder="Write a message…"></textarea></label>
    <div><button type="submit">Send message</button> {action}</div><output role="status"></output></form></details>'''

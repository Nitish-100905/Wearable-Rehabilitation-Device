"""One exercise per focused account. Targets are fixtures for the local simulator."""
import arm,json
from html import escape

FOCUS=[
 ("elbow",70,4,2.0,"Bend and straighten your elbow. Keep your upper arm close to your side."),
 ("shoulder",55,5,2.6,"Raise and lower your upper arm. Keep your chest steady."),
 ("rotation",60,4,2.4,"Turn your forearm and return to the starting position. Keep your elbow still."),
 ("wrist",45,6,2.0,"Bend your wrist and return to the starting position. Keep your forearm still."),
 ("fist",65,5,2.2,"Close all five fingers together, then open your hand."),
 ("palm",0.8,4,2.5,"Press the palm sensor gently, then release between presses."),
 ("thumb",40,5,2.0,"Bend your thumb toward your palm, then release."),
 ("index",50,6,2.2,"Bend and straighten your index finger. Let the other fingers rest."),
 ("middle",55,5,2.4,"Bend and straighten your middle finger. Let the other fingers rest."),
 ("ring",45,4,2.6,"Bend and straighten your ring finger. Let the other fingers rest."),
 ("little",35,4,2.3,"Bend and straighten your little finger. Let the other fingers rest."),
]
def title(k):
    return "Whole arm · Reach and grasp" if k=="reach" else arm.PRESETS[k][0]

def focus(db,person):
    row=db.execute("SELECT exercise FROM focus WHERE patient=?",(person,)).fetchone()
    return row[0] if row else None

def roster(db,people,selected):
    items=[]
    for person in people:
        k=focus(db,person)
        label=person+(" · "+title(k) if k else "")
        items.append(f'<option value="{escape(person)}" {"selected" if person==selected else ""}>{escape(label)}</option>')
    return '<div class="roster"><label>Patient and rehabilitation focus<select id="roster">'+"".join(items)+'</select></label><a href="/new-patient">＋ Create patient account</a></div>'

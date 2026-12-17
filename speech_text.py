from tamil_neural import tamil_wav

TAMIL_CUES={
 'chest':'கையை மடக்கும்போது உடம்பும் கொஞ்சம் அசையுது. உடம்பை அசைக்காம முழங்கையை மட்டும் மடக்கிப் பாருங்க.',
 'reach':'கையை நீட்டும்போது உடம்பும் முன்னாடி வருது. உடம்பை நேரா வச்சு கையை மட்டும் நீட்டிப் பாருங்க.',
 'fast':'கொஞ்சம் வேகமா போயிடுச்சு. அடுத்த முறை மெதுவா பண்ணுங்க.',
 'slow':'கொஞ்சம் மெதுவா போயிடுச்சு. அடுத்த முறை வேகத்தை கொஞ்சம் கூட்டுங்க.',
 'short':'கொஞ்சம் முன்னாடியே நிறுத்திட்டீங்க. சிரமம் இல்லனா இன்னும் கொஞ்சம் மடக்கிப் பாருங்க.',
 'far':'கொஞ்சம் அதிகமா மடக்கிட்டீங்க. அடுத்த முறை கொஞ்சம் குறைச்சுக்கோங்க.',
 'steady':'நல்லா பண்றீங்க. இதே வேகத்துல தொடருங்க.'
}

def trend(report,ta):
    across=report.get('across_plans') or {}
    scores=across.get('errors',[])
    if len(scores)>1:
        if across.get('improved'):
            return 'முன்னாடி செஞ்சதை விட இப்போ இலக்குக்கு இன்னும் நெருக்கமா வந்திருக்கீங்க.' if ta else 'You moved closer to your original goal over the last few sets.'
        if max(scores)-min(scores)<=1:
            return 'இதுக்கு முன்னாடி செஞ்சதுக்கும் இப்போ செஞ்சதுக்கும் பெரிய வித்தியாசம் இல்ல.' if ta else 'Your distance from the goal stayed about the same.'
        if all(b>a+1 for a,b in zip(scores,scores[1:])):
            return 'கடந்த சில முறையா இலக்குக்கும் உங்க அசைவுக்கும் உள்ள வித்தியாசம் கூடிக்கிட்டே வருது.' if ta else 'Your movement has been getting farther from your original goal.'
        return 'கடந்த சில முறையா உங்க அசைவு ஒவ்வொரு தடவையும் கொஞ்சம் மாறுது.' if ta else 'Your results have varied across recent sets.'
    history=report.get('coaching',{}).get('history',[])
    if not history:return ''
    m=next(x for x in report['metrics'] if x['metric']=='range')
    delta=abs(history[0]['span']-m['target'])-abs(m['difference'])
    if abs(delta)<=.03*m['target']:
        return 'போன தடவை மாதிரியே இந்த தடவையும் பண்ணிருக்கீங்க.' if ta else 'You were about as close to the goal as last time.'
    if delta>0:return 'போன தடவையை விட இப்போ இலக்குக்கு இன்னும் கொஞ்சம் நெருக்கமா வந்திருக்கீங்க.' if ta else 'You were closer to the goal than last time.'
    return 'போன தடவையை விட இந்த தடவை இலக்குக்கும் உங்க அசைவுக்கும் கொஞ்சம் வித்தியாசம் அதிகமா இருக்கு.' if ta else 'You were farther from the goal than last time.'

def speech(report,language='en'):
    ta=language=='ta'
    c=report.get('coaching') or {}
    m={x['metric']:x for x in report.get('metrics',[])}
    if not all(m.get(k,{}).get('valid') for k in ('count','range','tempo')):
        return 'இந்த முறை அசைவு சரியா பதிவாகல. உங்க சிகிச்சையாளர்கிட்ட பேசிப் பாருங்க.' if ta else 'There were too few reliable readings. Please ask your clinician to review the recording.'
    if not ta:
        text=c.get('summary') or report.get('feedback',{}).get('text','')
        for old,new in [('Your pace matched the plan.', 'Your pace was right on target.'),('the planned movement','your goal'),('the planned range','the target range'),('the planned height','the target height'),('than planned','than the goal')]:
            text=text.replace(old,new)
        text=text.replace('more slowly than the goal','more slowly than intended').replace('farther than the goal','past the goal').replace('harder than the goal','too hard').replace('higher than the goal','above the target height')
        return ' '.join(filter(None,(text,c.get('motion'),trend(report,False))))

    parts=['பயிற்சியை முழுசா முடிச்சிட்டீங்க.' if m['count']['status']=='met' else 'இந்த முறை பயிற்சியில ஒரு பகுதியை முடிச்சிருக்கீங்க.']
    span=m['range']
    low=span['difference']<0
    met=span['status']=='met'
    exercise=report.get('exercise')
    joint={'Elbow flexion':'முழங்கையை','Index flexion':'ஆள்காட்டி விரலை','Thumb flexion':'கட்டை விரலை',
           'Middle flexion':'நடுவிரலை','Ring flexion':'மோதிர விரலை','Little flexion':'சுண்டு விரலை',
           'Wrist flexion':'மணிக்கட்டை','Five-finger closing':'ஐந்து விரல்களையும்'}.get(exercise)
    if 'reach' in report and len(report['reach'].get('rows',[]))==8 and all(x['rule']=='Within range' for x in report['reach']['rows']):
        parts.append('தோள்ல இருந்து விரல்கள் வரைக்கும் எல்லா அசைவும் சரியா இருந்தது.')
    elif exercise=='Palm pressure' or span['target']<=1:
        parts.append('சரியான அளவுக்கு அழுத்தம் கொடுத்தீங்க.' if met else 'கொஞ்சம் லேசா அழுத்தியிருக்கீங்க.' if low else 'கொஞ்சம் பலமா அழுத்திட்டீங்க.')
    elif joint or 'reach' in report:
        joint=joint or 'முழங்கையை'
        parts.append(joint+(' சரியான அளவுக்கு மடக்கினீங்க.' if met else ' கொஞ்சம் குறைவா மடக்கினீங்க.' if low else ' கொஞ்சம் அதிகமா மடக்கினீங்க.'))
    elif exercise=='Upper-arm raise':
        parts.append('கையை சரியான உயரத்துக்கு தூக்கினீங்க.' if met else 'கையை கொஞ்சம் குறைவா தூக்கினீங்க.' if low else 'கையை கொஞ்சம் அதிகமா தூக்கினீங்க.')
    elif exercise=='Forearm rotation':
        parts.append('கையை சரியான அளவுக்கு திருப்பினீங்க.' if met else 'கையை கொஞ்சம் குறைவா திருப்பினீங்க.' if low else 'கையை கொஞ்சம் அதிகமா திருப்பினீங்க.')
    else:
        parts.append('அசைவு சரியா இருந்தது.' if met else 'அசைவு கொஞ்சம் குறைவா இருந்தது.' if low else 'அசைவு கொஞ்சம் அதிகமா இருந்தது.')
    pace=m['tempo']
    parts.append('வேகமும் சரியா இருந்தது.' if pace['status']=='met' else TAMIL_CUES['fast' if pace['difference']<0 else 'slow'])
    motion=c.get('motion','')
    if any(k in motion for k in ('moved along','turned along','turned more')):
        parts.append('கையோட சேர்ந்து உடம்பும் கொஞ்சம் அசைஞ்சது. அடுத்த முறை உடம்பை நேரா வச்சுக்கோங்க.')
    elif 'steadier' in motion:parts.append('போன தடவையை விட இந்த முறை உடம்பு அசையாம நல்லா பார்த்துக்கிட்டீங்க.')
    elif 'fairly still' in motion:parts.append('உடம்பை அசைக்காம நல்லா பண்ணீங்க.')
    elif 'unavailable' in motion:parts.append('உடம்பு அசைஞ்சதா இல்லையான்னு இந்த முறை பதிவாகல.')
    parts.append(trend(report,True))
    return ' '.join(parts).strip()

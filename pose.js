function pose(canvas,read,highlight,primary,selected){
 const g=canvas.getContext('2d'),rad=Math.PI/180;
 const tilt=(p,axis='x')=>Math.atan2(read(p+'_acc_'+axis),read(p+'_acc_z'));
 const points=[];
 const finger=['thumb','index','middle','ring','little'].includes(primary);
 const height=finger?630:440;
 if(canvas.height!==height)canvas.height=height;
 g.clearRect(0,0,720,height);
 const ink='#143d50',flex='#be531c',imu='#007b79',pressure='#7547bb';
 function text(str,x,y,size=16,color=ink){
   g.fillStyle=color;g.font='600 '+size+'px Segoe UI';g.fillText(str,x,y);
 }
 function move(p,len,a){return [p[0]+len*Math.cos(a),p[1]+len*Math.sin(a)]}
 function line(p,q,width,color){
   g.beginPath();g.lineCap='round';g.moveTo(...p);g.lineTo(...q);g.strokeStyle=color;g.lineWidth=width;g.stroke()
 }
 function joint(p,r,color){g.fillStyle=color;g.beginPath();g.arc(...p,r,0,Math.PI*2);g.fill()}
 function sensor(p,id,color,label,dx,dy){
   let channel=color===imu?id+'_gyro_'+(primary==='rotation'?'x':'y'):id;
   if(label){
     const end=[p[0]+dx,p[1]+dy];
     line(p,end,1.6,color);text(label,end[0]+(dx<0?-g.measureText(label).width-5:5),end[1]+5,15);
   }
   if(channel===selected||selected.startsWith(id+'_'))joint(p,15,'#f4cc69');
   joint(p,10,'white');joint(p,7,color);joint(p,2.6,'white');points.push({p,channel})
 }
 text('Arm & torso',20,29,20);text('Hand detail',466,29,20);
 line([447,14],[447,403],1,'#bfd4d6');
 const chest=tilt('chest'),raise=tilt('upper_arm'),roll=primary==='reach'?0:tilt('forearm','y');
 const shoulder=[117+40*Math.sin(chest),139],armAngle=(primary==='reach'?1.29:.61)-raise;
 const elbow=move(shoulder,119,armAngle);
 const angle=armAngle-read('elbow')*rad;
 const wrist=move(elbow,109,angle);
 const handAngle=angle-((primary==='wrist'||primary==='reach')?read('wrist')*rad:0);
 const hand=move(wrist,33,handAngle);
 const torso=move(shoulder,170,1.73-chest);
 line(shoulder,torso,81,highlight?'#e5a16b':'#94bbbf');
 joint([shoulder[0]-8,77],31,'#75a6b0');
 line(shoulder,elbow,43,'#377e8d');line(elbow,wrist,34,'#4f9d9b');
 line(wrist,hand,29,'#206476');
 for(let i=-2;i<=2;i++){
   let knuckle=move(hand,i*5,handAngle+Math.PI/2);
   const bend=read(['thumb','index','middle','ring','little'][i+2])*rad;
   line(knuckle,move(knuckle,24*Math.cos(bend*.8),handAngle+i*.12),5,'#246675');
 }
 sensor(move(shoulder,118,1.73-chest),'chest',imu,'Chest',-37,52);
 sensor(move(shoulder,54,armAngle),'upper_arm',imu,'Upper arm',20,-52);
 sensor(elbow,'elbow',flex,'Elbow',-12,52);
 sensor(move(elbow,53,angle),'forearm',imu,'Forearm',-32,54);
 sensor(move(wrist,16,handAngle),'hand',imu,'Hand',28,-35);
 const width=65*Math.cos(roll*.8);
 const center=[579,250];
 line([579,347],center,65,'#548f99');
 g.fillStyle='#79b0ae';g.beginPath();g.roundRect(579-width,192,width*2,121,33);g.fill();
 const names=['thumb','index','middle','ring','little'];
 const tips=[];
 for(let i=0;i<5;i++){
   const base=i===0?[579-width+6,258]:[579+width*(i-2.5)*.53,207];
   const bend=Math.min(1.5,Math.max(0,read(names[i])*rad));
   const length=[42,48,56,51,40][i],a=i===0?-2.46:-Math.PI/2+(i-2.5)*.10;
   const middle=move(base,length*Math.cos(bend*.75),a);
   const tip=move(middle,length*.9*Math.cos(bend*1.45),a+bend*.27);
   line(base,middle,23,names[i]===primary?'#008a7f':'#548f99');line(middle,tip,20,names[i]===primary?'#005d62':'#407e8b');
   tips.push(middle);
 }
 names.forEach((id,i)=>{
   const x=[479,519,557,601,657][i],y=i===0?174:70+(i%2)*18;
   line(tips[i],[x,y+6],1.2,flex);text(['Thumb','Index','Middle','Ring','Little'][i],x-18,y,13);
   sensor(tips[i],id,flex)
 });
 joint(center,12+Math.min(20,Math.max(0,read('palm')*22)),'#c9b4f1');
 sensor(center,'palm',pressure,'Palm',63,25);
 text('Palm pressure  '+Math.max(0,read('palm')).toFixed(2)+' rel.',463,402,15);
 if(finger){
   const pos=names.indexOf(primary),src=tips[pos],value=Math.max(0,read(primary)),bend=Math.min(110,value)*rad;
   const name=primary[0].toUpperCase()+primary.slice(1);
   g.save();g.strokeStyle='#b9621e';g.lineWidth=2;g.setLineDash([5,5]);
   g.beginPath();g.moveTo(src[0],src[1]);const rail=pos<3?450:699;g.lineTo(rail,src[1]);g.lineTo(rail,418);g.lineTo(612,418);g.lineTo(612,438);g.stroke();g.restore()
   joint(src,14,'#ffcd71');joint(src,9,'white');joint(src,6,flex);joint(src,2,'white')
   g.fillStyle='#fffaf0';g.strokeStyle='#dda45c';g.lineWidth=2;
   g.beginPath();g.roundRect(12,438,696,181,18);g.fill();g.stroke()
   joint([612,438],6,flex)
   text(name+' finger',36,486,26);text('SIDE VIEW',36,514,15,'#91511c')
   text(value.toFixed(1)+'°',36,563,34,imu)
   const base=[377,493],a=move(base,72,-.06+bend*.42),b=move(a,54,-.06+bend*1.06),tip=move(b,39,-.06+bend*1.46);
   g.save();g.setLineDash([6,5]);line(base,[570,493],2,'#aebfc0');g.restore()
   line([262,501],base,44,'#83b9b8');line(base,a,33,'#086975');line(a,b,29,'#15857f');line(b,tip,26,'#20a595')
   for(const v of [base,a,b])joint(v,6,'#f6ffff')
   line([base[0],base[1]-17],[a[0],a[1]-17],6,flex)
   joint([base[0]+29,base[1]-17+(a[1]-base[1])*.4],5,'white')
   text('Flex sensor',261,584,16,flex);line([355,578],[366,543],1.6,flex);line([366,543],[377,475],1.6,flex)
 }else text('Forearm roll  '+(roll/rad).toFixed(1)+'°',24,402,15);
 canvas.sensorPoints=points;
}

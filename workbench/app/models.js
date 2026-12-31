import {dressWorld} from './world';
import {industrial,industrialSpec} from './industrial';
import {field,fieldSpec} from './field';
import {service,serviceSpec} from './service';
import {welding} from './welding';
import {press} from './press';
import {warehouse} from './warehouse';
const builders={industrial,field,service};
const specifications={industrial:industrialSpec,field:fieldSpec,service:serviceSpec};
export function describe(task){
 if(task.group==='Flatbed UV printing')return {operation:task.group,parts:task.parts,stages:['Register stock','Print upper bands','Advance colour pass','Print lower bands','Park carriage']};
 if(task.key==='0-0')return {operation:'Arc welding',parts:['Six-axis arm and welding power source','Wire feeder and torch','Steel fixture with toggle clamps','Extraction, shielding and cell interlocks'],stages:['Approach fixture','Start arc','Trace seam','Finish pass','Retract torch']};
 if(task.key==='50-0')return {operation:'Carton transfer',parts:['Autonomous mobile base and charging dock','Powered roller deck','Conveyor and receiving sensor','Route scanner and fleet controller'],stages:['Check load','Leave dock','Transit','Align rollers','Deliver carton']};
 return specifications[task.family](task);
}
export function buildScene(scene,task){
 const animate=build(scene,task);
 dressWorld(scene,task);
 // Real robot joints are posed after each step of the underlying motion.
 return (...args)=>{animate(...args);scene.userData.syncs?.forEach(sync=>sync());};
}
function build(scene,task){
 if(task.key==='0-0')return welding(scene);
 if(task.key==='50-0')return warehouse(scene);
 if(task.group==='Flatbed UV printing')return press(scene);
 return builders[task.family](scene,task);
}
export function disposeScene(scene){
 const resources=new Set();
 scene.traverse(obj=>{
  if(obj.geometry)resources.add(obj.geometry);
  if(obj.isInstancedMesh)resources.add(obj);
  if(obj.shadow)resources.add(obj.shadow);
  for(const material of [obj.material].flat().filter(Boolean)){
   resources.add(material);
   for(const key of Object.keys(material))if(material[key]?.isTexture)resources.add(material[key]);
  }
 });
 resources.forEach(resource=>resource.dispose());
}

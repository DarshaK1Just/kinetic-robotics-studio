#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
cp ../index.html public/field-guide.html
cp PROCUREMENT.md public/procurement.md
cp CATALOG-EVIDENCE.md public/catalog-evidence.md
mkdir -p public/atlas && cp ../assets/atlas/*.webp public/atlas/
mkdir -p public/polyhaven && cp -r ../assets/polyhaven/. public/polyhaven/
mkdir -p public/robots && cp ../assets/robots/*.glb public/robots/
mkdir -p public/films-media
for f in solar weeder rov drone amr pharma surgical delta quadruped cnc humanoid excavator scara pipettor cobot wheelchair rehab harvest bridge powerline roof fishfarm reef hull palletise tending grind paint serverroom substation hospital cleaning mine rubble haulage meal printing waterjet orchard forestry; do cp ../research_notes/bench/$f/$f-motion.mp4 public/films-media/$f.mp4; done
cp ../research_notes/bench/weld-motion.mp4 public/films-media/weld.mp4
for f in solar/{wide,medium,macro} weeder/{wide,macro,under} rov/{side,contact,wide} drone/{wide,close,drone_camera} amr/{aisle,robot,stopped} pharma/{needles,line,isolator} surgical/{theatre,handover,ports} delta/{pick,cell,above} quadruped/{walk,step,robot_camera} cnc/{cutting,gantry,machine} humanoid/{squat,place,hall} excavator/{dig,dump,machine} scara/{place,board,cell} pipettor/{dispense,aspirate,plate} cobot/{drive,pick,cell} wheelchair/{grasp,offer,room} rehab/{session,cradle,mat} harvest/{aisle,pick,crate} bridge/{site,drone,bearing} powerline/{site,drone,string} roof/{site,fault,crack} fishfarm/{pen,tear,vehicle} reef/{transect,coral,vehicle} hull/{hull,fouling,vehicle} palletise/{cell,pick,place} tending/{cell,vise,tray} grind/{cell,grinding,finish} paint/{booth,gun,panel} serverroom/{site,reading,robot_camera} substation/{site,reading,robot_camera} hospital/{arrive,stopped,detail} cleaning/{arrive,stopped,detail} mine/{heading,dig,load} rubble/{site,clear,dump} haulage/{road,tip,quarry} meal/{room,scoop,offer} printing/{machine,nozzle,part} waterjet/{machine,jet,parts} orchard/{row,pick,bin} forestry/{clearing,grab,bunk}; do cp ../research_notes/bench/$f.jpg public/films-media/${f/\//-}.jpg; done
for f in wide medium macro; do cp ../research_notes/bench/stills/$f.jpg public/films-media/weld-$f.jpg; done

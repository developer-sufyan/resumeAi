"use client";
import { Canvas, useFrame } from "@react-three/fiber";
import { useGLTF } from "@react-three/drei";
import { useReducedMotion } from "motion/react";
import { Component, Suspense, useEffect, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";
import * as THREE from "three";

function Poster() { return <div className="island-poster" role="img" aria-label="A pine-covered rocky island with an alpine cabin"/>; }
class SceneBoundary extends Component<{children:ReactNode},{failed:boolean}> {
  state={failed:false};
  static getDerivedStateFromError(){return {failed:true};}
  render(){return this.state.failed ? <Poster/> : this.props.children;}
}
type Pointer = {x:number;y:number;hover:boolean};
function Diorama({pointer, reduced, onReady}:{pointer:{current:Pointer};reduced:boolean;onReady:()=>void}) {
  const {scene}=useGLTF("/alpine-island.glb");
  const asset=useMemo(()=>scene.clone(true),[scene]);
  const root=useRef<THREE.Group>(null);
  const spin=useRef(-.24);
  const speed=useRef(.10);
  const elapsed=useRef(0);
  const rocks=useMemo(()=>asset.getObjectsByProperty("isMesh",true)
    .filter(item=>item.name.startsWith("Fragment_"))
    .map((item,index)=>({item,index,base:item.position.y})),[asset]);
  useEffect(()=>{onReady();},[onReady]);
  useFrame((_,delta)=>{
    const model=root.current;
    if(!model||reduced)return;
    const t=elapsed.current+=Math.min(delta,.05);
    const input=pointer.current;
    speed.current=THREE.MathUtils.damp(speed.current,input.hover ? .68 : .105,2.3,delta);
    spin.current+=speed.current*delta;
    model.rotation.y=THREE.MathUtils.damp(model.rotation.y,spin.current+input.x*.26,5,delta);
    model.rotation.x=THREE.MathUtils.damp(model.rotation.x,input.y*.14,4,delta);
    model.position.y=.22+Math.sin(t*1.15)*.075;
    model.position.x=THREE.MathUtils.damp(model.position.x,input.x*.12,4,delta);
    for(const {item,index,base} of rocks){
      item.position.y=base+Math.sin(t*(.75+index*.05)+index)*.11;
      item.rotation.y+=delta*(.12+index*.007);
    }
  });
  return <group ref={root} position={[0,.22,0]} rotation={[0,-.24,0]}><primitive object={asset}/></group>;
}
export default function Island(){
  const reduce=useReducedMotion();
  const pointer=useRef({x:0,y:0,hover:false});
  const [ready,setReady]=useState(false);
  const [enabled,setEnabled]=useState(false);
  useEffect(()=>{
    try {setEnabled(Boolean(document.createElement("canvas").getContext("webgl2")));} catch {}
  },[]);
  const onReady=useMemo(()=>()=>setReady(true),[]);
  return <div className="island" aria-label="Interactive alpine island"
    onPointerMove={event=>{
      const bounds=event.currentTarget.getBoundingClientRect();
      pointer.current={hover:true,x:(event.clientX-bounds.left)/bounds.width*2-1,y:(event.clientY-bounds.top)/bounds.height*2-1};
    }} onPointerLeave={()=>{pointer.current={x:0,y:0,hover:false};}}>
    {(!enabled || !ready) && <Poster/>}
    {enabled && <SceneBoundary><div className={ready ? "island-canvas ready" : "island-canvas"}>
      <Canvas dpr={[1,1.5]} frameloop={reduce ? "demand" : "always"} camera={{position:[5.4,3.15,8.5],fov:34}} gl={{alpha:true,antialias:true}}>
        <hemisphereLight args={["#e7edf5","#9f8b70",2.35]}/>
        <directionalLight position={[-4,7,2]} intensity={2.55} color="#fff0d2"/>
        <directionalLight position={[3,1,-5]} intensity={1.35} color="#d1e2f0"/>
        <Suspense fallback={null}><Diorama pointer={pointer} reduced={Boolean(reduce)} onReady={onReady}/></Suspense>
      </Canvas></div></SceneBoundary>}
  </div>;
}

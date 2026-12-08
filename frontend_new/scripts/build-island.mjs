import {mkdir, readFile, writeFile} from "node:fs/promises";
import * as T from "three";
import {GLTFExporter} from "three/addons/exporters/GLTFExporter.js";
import {mergeGeometries, mergeVertices} from "three/addons/utils/BufferGeometryUtils.js";

globalThis.FileReader = class {
  async readAsArrayBuffer(blob) {
    this.result = await blob.arrayBuffer();
    this.onloadend?.();
  }
};
let seed=27649;
const random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
const scene=new T.Scene();
const island=new T.Group();island.name="Alpine_Diorama";scene.add(island);
const colors=new Map();
const moss=new T.Color("#4d5524");
const soil=new T.Color("#30271e");
const lightStone=new T.Color("#756c59");
const darkStone=new T.Color("#322e29");
const jitter=(span)=> (random()-.5)*span;
function colored(geometry, color, roughness=.92, metalness=0, emission=null, texture="") {
  const rgb = new Float32Array(geometry.attributes.position.count * 3);
  const c=new T.Color(color);
  for(let i=0;i<rgb.length;i+=3){
    const p=geometry.attributes.position;
    const v=i/3;
    const shade=.83+.34*(.5+.5*Math.sin(31*p.getX(v)+53*p.getY(v)+37*p.getZ(v)));
    rgb[i]=c.r*shade;rgb[i+1]=c.g*shade;rgb[i+2]=c.b*shade;
  }
  geometry.setAttribute("color",new T.BufferAttribute(rgb,3));
  const key=[roughness,metalness,emission,texture].join("/");
  if(!colors.has(key))colors.set(key,{geometries:[],material:new T.MeshStandardMaterial({
    name:texture,vertexColors:true,roughness,metalness,...(emission ? {emissive:emission,emissiveIntensity:.32} : {})
  })});
  colors.get(key).geometries.push(geometry.index ? geometry.toNonIndexed() : geometry);
}
function box(x,y,z,w,h,d,color, rough=.82, metal=0, emission=null){
  colored(new T.BoxGeometry(w,h,d).translate(x,y,z),color,rough,metal,emission);
}
function terrainSurface(x,z){
  return .16+Math.sin(x*2.1+z)*.07 + Math.sin(z*2.5-x)*.08 + Math.cos(x*4-z*3)*.026;
}
function cutTerrain() {
  const ringCount=24, sides=100;
  const rings=[];
  for(let ring=0;ring<=ringCount;ring++){
    const row=[];
    for(let j=0;j<sides;j++){
      const a=j/sides*Math.PI*2;
      const rim=1+.105*Math.sin(a*5)+.048*Math.cos(a*11)+.045*Math.sin(a*19);
      let distance, y, top=ring<=12;
      if(top){distance=.004+(ring/12)*rim;}
      else {
        const t=(ring-12)/(ringCount-12);
        distance=rim*Math.pow(1-t,.67)+.012;
        distance*=1+.10*Math.sin(j*2.17+ring*1.13)+.11*Math.sin(a*8-ring*.33);
      }
      const x=Math.cos(a)*2.36*distance, z=Math.sin(a)*1.65*distance;
      y=top?terrainSurface(x,z)+jitter(.10):terrainSurface(x,z)-((ring-12)/12)*2.23+jitter(.20);
      row.push({x,y,z,top,ring});
    } rings.push(row);
  }
  const positions=[],rgb=[];
  function point(v) {
    positions.push(v.x,v.y,v.z);
    const variation=random();
    const color=v.top ? soil.clone().lerp(moss,.60+variation*.4)
      : darkStone.clone().lerp(lightStone,Math.max(0,Math.sin(v.x*6+v.z*4+v.ring*1.4)*.5+variation*.62));
    if(!v.top && v.ring < 16 && variation > .55)color.lerp(moss,.68);
    rgb.push(color.r,color.g,color.b);
  }
  for(let r=0;r<ringCount;r++)for(let j=0;j<sides;j++){
    const k=(j+1)%sides;
    [rings[r][j],rings[r][k],rings[r+1][j],rings[r+1][j],rings[r][k],rings[r+1][k]].reverse().forEach(point);
  }
  const geometry=new T.BufferGeometry();
  geometry.setAttribute("position",new T.Float32BufferAttribute(positions,3));
  geometry.setAttribute("color",new T.Float32BufferAttribute(rgb,3));
  const uv=[];
  for(let i=0;i<positions.length;i+=3){
    uv.push(positions[i]*.66+positions[i+2]*.31,positions[i+1]*.76+positions[i+2]*.52);
  }
  geometry.setAttribute("uv",new T.Float32BufferAttribute(uv,2));
  geometry.computeVertexNormals();
  island.add(new T.Mesh(geometry,new T.MeshStandardMaterial({name:"stone",vertexColors:true,roughness:1,side:T.DoubleSide})));
}
cutTerrain();
const palette=["#263721","#344427","#3e4c27","#526037","#465735","#293b23","#5d6637"];
function tree(x,z,h){
  const base=terrainSurface(x,z)-.06;
  colored(new T.CylinderGeometry(.025*h,.045*h,h,6).translate(x,base+h/2,z),"#54402b");
  for (let tier=0;tier<8;tier++){
    const t=tier/8, width=h*(.30-.24*t);
    const y=base+h*(.3+t*.68);
    const count=5;
    for(let i=0;i<count;i++){
      const angle=i/count*Math.PI*2+tier*.8;
      const twig=new T.IcosahedronGeometry(1,tier%3===0 ? 1 : 0)
        .scale(width*(.47+random()*.19),h*(.15+random()*.07),width*.34)
        .rotateZ(.33).rotateY(-angle)
        .translate(x+Math.cos(angle)*width*.53+jitter(.035),y+jitter(.085),z+Math.sin(angle)*width*.53);
      colored(twig,palette[(tier+i+Math.floor(random()*4))%palette.length],.92,0,null,"pine");
    }
  }
  colored(new T.ConeGeometry(h*.075,h*.33,7).translate(x,base+h*1.02,z),palette[3]);
}
for(let i=0;i<40;i++){
  const angle=random()*Math.PI*2, radius=.28+Math.sqrt(random())*.63;
  const x=Math.cos(angle)*2.30*radius,z=Math.sin(angle)*1.52*radius;
  if(x>-.35 && z>-.58 && x<1.5)continue;
  tree(x,z,.43+random()*1.32);
}
tree(-1.38,-.47,1.95);tree(-.83,-.95,1.55);tree(-1.45,.28,1.48);tree(.1,-1.15,1.39);
for(let i=0;i<230;i++){
  const a=random()*Math.PI*2,r=Math.sqrt(random())*.99;
  const x=Math.cos(a)*2.3*r,z=Math.sin(a)*1.62*r;
  if(x>-.07&&x<1.65&&z>-.55&&z<.78) continue;
  const size=.031+random()*.13;
  colored(new T.IcosahedronGeometry(size,1).scale(1.35,.45,1).translate(x,terrainSurface(x,z)+.025,z),
    random()>.18?palette[Math.floor(random()*palette.length)]:"#817464");
}
const wood="#69482c", black="#191f1e", metal="#a4a299", glass="#aca378";
box(.76,.24,.18,1.8,.13,1.33,"#6f6e5b");
box(.67,.52,.02,1.42,.59,.95,wood);
box(.65,.85,.02,1.67,.075,1.11,black);
box(.57,.98,-.08,1.24,.28,.72,wood);
box(.57,1.15,-.08,1.47,.071,.91,metal);
box(1.36,.48,.15,.55,.33,.78,wood);
box(1.36,.67,.15,.67,.058,.92,black);
box(.68,.55,.502,1.28,.43,.025,glass,.25,.35,"#ffcd78");
box(.57,1.01,.29,1.09,.19,.018,glass,.27,.35,"#ffbc71");
box(1.44,.52,.012,.025,.37,.66,glass,.24,.42,"#e8a35c");
for(let x=.06;x<=1.31;x+=.205)box(x,.55,.524,.025,.46,.035,black);
for(let x=.08;x<=1.08;x+=.165)box(x,1.01,.307,.019,.22,.023,black);
box(.68,.49,.528,1.32,.027,.025,black);
for(let i=0;i<9;i++)box(1.28,.175+i*.004,.81+i*.017,.61,.04,.07,"#807264");
for(let j=0;j<22;j++)box(.74,.24,.55+j*.012,1.69,.033,.009,"#63503a");
for(const {geometries,material} of colors.values()){
  const geometry=mergeGeometries(geometries);
  if(geometry)island.add(new T.Mesh(mergeVertices(geometry),material));
}
for(let i=0;i<11;i++){
  const a=random()*Math.PI*2, r=.45+random()*1.65, s=.065+random()*.13;
  const rock=new T.Mesh(new T.IcosahedronGeometry(s,1),new T.MeshStandardMaterial({color:i%2?"#50483c":"#72634c",roughness:1,flatShading:true}));
  rock.name="Fragment_"+i;rock.position.set(Math.cos(a)*r,-.8-random()*1.9,Math.sin(a)*r);
  rock.scale.set(1,.7+random()*1.45,1.13);rock.rotation.set(random()*3,random()*3,random()*3);
  island.add(rock);
}
const asset=await new GLTFExporter().parseAsync(scene,{binary:true});
await mkdir("public",{recursive:true});
const exported=Buffer.from(asset);
const jsonLength=exported.readUInt32LE(12);
const json=JSON.parse(exported.subarray(20,20+jsonLength).toString());
const chunks=[exported.subarray(28+jsonLength)];
let offset=chunks[0].length;
json.images=[];json.textures=[];
json.samplers=[{wrapS:10497,wrapT:10497}];
for(const name of ["stone","pine"]){
  const image=await readFile(new URL("./textures/"+name+".jpg",import.meta.url));
  const bufferView=json.bufferViews.length;
  json.bufferViews.push({buffer:0,byteOffset:offset,byteLength:image.length});
  const index=json.images.length;
  json.images.push({name,mimeType:"image/jpeg",bufferView});
  json.textures.push({source:index,sampler:0});
  for(const material of json.materials.filter(item=>item.name===name)){
    material.pbrMetallicRoughness ??= {};
    material.pbrMetallicRoughness.baseColorTexture={index};
  }
  const padding=Buffer.alloc((4-image.length%4)%4);
  chunks.push(image,padding);offset+=image.length+padding.length;
}
json.buffers[0].byteLength=offset;
const data=Buffer.from(JSON.stringify(json));
const padded=Buffer.concat([data,Buffer.alloc((4-data.length%4)%4,32)]);
const header=Buffer.alloc(20);
header.write("glTF",0);header.writeUInt32LE(2,4);
header.writeUInt32LE(28+padded.length+offset,8);
header.writeUInt32LE(padded.length,12);header.write("JSON",16);
const binHeader=Buffer.alloc(8);
binHeader.writeUInt32LE(offset,0);binHeader.write("BIN",4);
await writeFile("public/alpine-island.glb",Buffer.concat([header,padded,binHeader,...chunks]));


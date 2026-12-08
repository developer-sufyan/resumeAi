"use client";
import { useEffect, useId, useState } from "react";
import { motion, animate, useReducedMotion } from "motion/react";
import { Activity, ArrowUpRight, ChartNoAxesColumn, UsersRound } from "lucide-react";

const months = ["Mar", "Apr", "May", "Jun", "Jul", "Aug"];
const groups = ["Junior", "Middle", "Senior"];
const values = [[26,32,45,49,68,73],[19,29,40,58,62,83],[22,42,48,65,76,91]];
const chartHeight = 116;
export function Counter({value, digits = 0}: {value: number; digits?: number}) {
  const reduced = useReducedMotion();
  const [current, setCurrent] = useState(0);
  useEffect(() => {
    const animation = animate(0, value, {duration: reduced ? 0 : .68, onUpdate: setCurrent});
    return () => animation.stop();
  }, [value, reduced]);
  return <>{current.toLocaleString("en-US", {minimumFractionDigits: digits, maximumFractionDigits: digits})}</>;
}

export function SalaryChart({level, setLevel}: {level: number; setLevel: (value: number) => void}) {
  const stripes = useId();
  const [month, setMonth] = useState(4);
  const points = values[level].map((value, index) => [16 + index * 51, chartHeight - value]);
  const line = points.map(point => point.join(",")).join(" ");
  const [x,y] = points[month];
  return <section className="glass salary-card entrance">
    <div className="metric-label">Salary expectations <ArrowUpRight size={15}/></div>
    <svg className="salary-chart" viewBox="0 0 290 122" role="img" aria-label={groups[level] + " illustrative salary trend"}>
      <defs><pattern id={stripes} width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(40)">
        <path d="M0 0v5" stroke="#d4ff00" strokeOpacity=".21" strokeWidth="1.5"/>
      </pattern></defs>
      {[28,58,88,116].map(pos => <path key={pos} d={`M16 ${pos}H271`} stroke="#e2eade" strokeOpacity=".12" strokeDasharray="3 4"/>)}
      <polygon points={`16,116 ${line} 271,116`} fill={`url(#${stripes})`}/>
      <motion.polyline points={line} fill="none" stroke="#d4ff00" strokeWidth="1.6" initial={{pathLength: 0}} animate={{pathLength: 1}} transition={{duration: .9}}/>
      <path d={`M${x} ${y}V116`} stroke="#d4ff00" strokeOpacity=".48" strokeDasharray="2 4"/>
      <circle cx={x} cy={y} r="8" fill="#d4ff00" fillOpacity=".2"/><circle cx={x} cy={y} r="4" fill="#d4ff00"/>
      <rect x={Math.min(246,Math.max(0,x - 18))} y={Math.max(0,y - 27)} width="36" height="17" rx="6" fill="#d4ff00"/>
      <text x={Math.min(264,Math.max(18,x))} y={Math.max(12,y - 15)} textAnchor="middle" fill="#192000" fontSize="9" fontWeight="800">{values[level][month]}%</text>
      {points.map(([position], index) => <rect key={position} x={position-20} y={0} width={42} height={120} fill="transparent" onPointerEnter={() => setMonth(index)}/>)}
    </svg>
    <div className="month-row">{months.map((name,index) => <button key={name} aria-pressed={month===index} onFocus={() => setMonth(index)} onMouseEnter={() => setMonth(index)} onClick={() => setMonth(index)}>{name}</button>)}</div>
    <div className="segments">{groups.map((label,index) => <button key={label} aria-pressed={level===index} onClick={() => setLevel(index)}>{label}</button>)}</div>
  </section>;
}
export function Metrics({level, setLevel}: {level: number; setLevel: (value: number) => void}) {
  const [bar, setBar] = useState(8);
  const bars = [20,29,22,36,25,40,32,49,42,57,44,61,50,66,50,58];
  return <aside className="metrics entrance" aria-label="Illustrative market analytics">
    <section className="glass metric"><div className="metric-label"><span>Candidates online</span><UsersRound size={15}/></div>
      <div className="candidate-row">{groups.map((label,index) => <button key={label} aria-pressed={level===index} onClick={() => setLevel(index)}>
        <strong><Counter value={[2574,4131,998][index]}/></strong><small>{label}</small></button>)}</div></section>
    <section className="glass metric"><div className="metric-label">ResumeAi index <Activity size={15}/></div>
      <strong className="big-number"><Counter value={[.27,.46,.63][level]} digits={2}/></strong>
      <div className="index-track"><motion.span animate={{width: [27,46,63][level] + "%"}}/></div>
      <div className="index-label"><span>Offers</span><span>Applications</span></div></section>
    <section className="glass metric"><div className="metric-label">Vacancies <ChartNoAxesColumn size={15}/></div>
      <div className="vacancy-row"><strong className="big-number"><Counter value={[8574,6390,3842][level]}/></strong>
      <div className="bars" aria-label="Illustrative vacancy trend">{bars.map((height,index) => <motion.button key={index}
        aria-label={`Period ${index+1}, index ${height+level*4}`} title={String(height+level*4)} aria-pressed={bar===index}
        onMouseEnter={() => setBar(index)} onFocus={() => setBar(index)} onClick={() => setBar(index)}
        initial={{height: 2}} animate={{height: (height+level*4)*.53}} transition={{delay: index*.022}}/>)}</div></div></section>
    <small className="analytics-note">Illustrative market analytics</small>
  </aside>;
}

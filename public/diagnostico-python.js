(()=>{
'use strict';
// Identificadores y estado exclusivos de Python.
const $=id=>document.getElementById('python-'+id);
const charts={};let demoData=null;
function setBusy(busy){['demo','analyze','clear','ref-file','test-file','fs'].forEach(id=>$(id).disabled=busy);}
function notice(s,error=false){$('message').textContent=s;$('message').classList.toggle('error',error);}
function parseCsv(csv){
  const lines=csv.replace(/\r/g,'').split('\n');const nums=[];
  for(const line of lines){if(!line.trim())continue;
    const parts=line.trim().split(/[;,\t]/);const value=Number(parts[parts.length-1].trim());
    if(Number.isFinite(value)&&parts[parts.length-1].trim()!=='')nums.push(value);
    else if(nums.length)throw new Error('CSV inválido: hay valores no numéricos dentro de la señal.');
  }
  if(nums.length>50000)throw new Error('La señal supera 50.000 muestras.');
  if(nums.length<4096)throw new Error('Se requieren al menos 4.096 muestras.');
  return nums;
}
async function readInput(id){const file=$(id).files[0];if(!file)throw new Error('Selecciona dos archivos CSV o carga el ejemplo.');if(file.size>1200000)throw new Error('Archivo demasiado grande.');return parseCsv(await file.text());}
async function loadDemo(){
  const [a,b]=await Promise.all(['ejemplos/referencia.csv','ejemplos/senal_anomala.csv'].map(path=>fetch(path).then(r=>{if(!r.ok)throw new Error('No se pudieron leer los CSV de ejemplo desde el servidor web.');return r.text();})));
  demoData={referencia:parseCsv(a),evaluacion:parseCsv(b)};$('fs').value='1024';$('ref-file').value='';$('test-file').value='';
  notice('Ejemplo cargado: referencia normal y señal con alteración simulada entre 3 y 5 segundos.');
}
function resetCharts(){Object.keys(charts).forEach(k=>{charts[k].destroy();delete charts[k];});}
function draw(id,x,series,xLabel,yLabel,threshold=null){
  const base={responsive:true,maintainAspectRatio:false,animation:false,parsing:false,normalized:true,interaction:{mode:'nearest',intersect:false},plugins:{legend:{labels:{color:'#d9eaf4'}},tooltip:{mode:'index',intersect:false}},scales:{x:{type:'linear',title:{display:true,text:xLabel,color:'#e4edf3'},ticks:{color:'#c7d7e0',maxTicksLimit:9},grid:{color:'#365064'}},y:{title:{display:true,text:yLabel,color:'#e4edf3'},ticks:{color:'#c7d7e0'},grid:{color:'#365064'}}}};
  const colors=['#58c5cf','#b89ce7','#e1bd7a'];const ds=series.map((s,i)=>({label:s.name,data:x.map((t,j)=>({x:t,y:s.y[j]})),borderColor:colors[i%colors.length],pointRadius:0,borderWidth:1.5,tension:0,fill:false}));
  if(threshold!==null)ds.push({label:'Umbral del modelo',data:x.map(t=>({x:t,y:threshold})),borderColor:'#efa2a2',borderDash:[8,5],pointRadius:0,borderWidth:1.4});
  charts[id]=new Chart($(id),{type:'line',data:{datasets:ds},options:base});
}
const float=v=>Number(v).toLocaleString('es-CO',{maximumFractionDigits:3});
function display(d){
  $('results').hidden=false;
  $('pct').textContent=float(d.porcentaje_anomalo)+' %';
  $('rms-ref').textContent=float(d.rms_referencia);
  $('rms-test').textContent=float(d.rms_evaluacion);
  $('win').textContent=Number(d.ventanas_analizadas).toLocaleString('es-CO');
  $('diagnosis').textContent=d.estado;
  $('notes').textContent=`Duración: ${float(d.duracion_segundos)} s. Referencia: ${float(d.porcentaje_referencia)} % de ventanas marcadas. Los resultados usan filtrado Butterworth, FFT/Welch e Isolation Forest.`;
  resetCharts();
  if(typeof Chart==='undefined'){notice('Python procesó los datos, pero Chart.js no se cargó. Revisa la conexión a Internet.',true);return;}
  draw('chart-signal',d.tiempo,[{name:'Evaluación',y:d.senal_evaluada},{name:'Referencia',y:d.senal_referencia}],'Tiempo (s)','Amplitud filtrada');
  draw('chart-spectrum',d.frecuencias,[{name:'Evaluación',y:d.psd_eval_db},{name:'Referencia',y:d.psd_ref_db}],'Frecuencia (Hz)','Densidad espectral (dB/Hz)');
  draw('chart-score',d.tiempo_ventanas,[{name:'Anomalía',y:d.puntaje_anomalia}],'Tiempo (s)','Puntuación 0–1',Number(d.umbral_modelo));
  $('results').scrollIntoView({behavior:'smooth',block:'start'});
}
$('demo').addEventListener('click',async()=>{setBusy(true);try{await loadDemo();}catch(e){notice(e.message,true);}finally{setBusy(false);}});
['ref-file','test-file'].forEach(id=>$(id).addEventListener('change',()=>{demoData=null;notice('Archivos seleccionados. Comprueba la frecuencia de muestreo.');}));
$('clear').addEventListener('click',()=>{demoData=null;$('ref-file').value='';$('test-file').value='';$('results').hidden=true;resetCharts();notice('Formulario limpio.');});
$('analyze').addEventListener('click',async()=>{
  setBusy(true);notice('Enviando datos a Python para procesamiento...');
  try{
    const fs=Number($('fs').value);if(!Number.isFinite(fs)||fs<500||fs>20000)throw new Error('Frecuencia fuera de 500–20.000 Hz.');
    const referencia=demoData?demoData.referencia:await readInput('ref-file');
    const evaluacion=demoData?demoData.evaluacion:await readInput('test-file');
    if(referencia.length!==evaluacion.length)throw new Error('Ambas señales deben tener igual número de muestras.');
    const min=Math.max(4096,16*Math.min(2048,Math.max(256,2**Math.ceil(Math.log2(fs/4)))));
    if(referencia.length<min||evaluacion.length<min)throw new Error(`Para esta frecuencia se requieren al menos ${min} muestras por señal.`);
    const response=await fetch('/analizar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({referencia,evaluacion,fs})});
    const obj=await response.json().catch(()=>null);if(!response.ok||!obj||obj.status!=='success')throw new Error(obj?.message||`No se pudo procesar (HTTP ${response.status}). Intenta nuevamente.`);
    display(obj.data);if(typeof Chart!=='undefined')notice('Análisis completado por Python.');
  }catch(e){notice(e.message||'Error no identificado.',true);}finally{setBusy(false);}
});
})();

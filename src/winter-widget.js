/* Compact winter generation widget; no external dependencies. */
(function(){
'use strict';
var W=window.ProChunoWinter,root=document.querySelector('[data-winter-widget]');
if(!W||!root)return;
var form=root.querySelector('form'),out=root.querySelector('#wh-out'),err=root.querySelector('#wh-err');
var data=JSON.parse(root.querySelector('#winter-home-data').textContent);
var city=root.querySelector('#wh-city'),kwp=root.querySelector('#wh-kwp'),soil=root.querySelector('#wh-soil');
function line(text){var p=document.createElement('p');p.textContent=text;out.appendChild(p);}
function number(n){return n.toLocaleString('en',{maximumFractionDigits:1});}
form.addEventListener('input',function(){out.hidden=true;err.hidden=true;});
form.addEventListener('change',function(){out.hidden=true;err.hidden=true;});
form.addEventListener('submit',function(e){
 e.preventDefault();var k=W.toNumber(kwp.value),s=W.toNumber(soil.value);
 if(!form.checkValidity()||!W.inRange(k,0.1,1000)||!W.inRange(s,0,100)){err.textContent='Enter 0.1–1000 kWp and 0–100% assumed soiling.';err.hidden=false;out.hidden=true;return;}
 var r=W.recovery(data,city.value,k,s);if(!r)return;
 out.replaceChildren();err.hidden=true;
 line(city.value+': '+number(k)+' kWp. Modeled Nov–Jan output: '+number(r.winterClean)+' kWh at the winter tilt scenario, or '+number(r.standardClean)+' kWh at standard tilt.');
 line('At '+number(s)+'% assumed additional soiling, cleaning recovers '+number(r.cleaningOnly)+' kWh at winter tilt. Cleaning plus winter tilt compared with a standard, dirty array: '+number(r.combined)+' kWh.');
 line('Long-term model with 14% system losses. Winter tilt is latitude +15°, not an optimized roof design.');
 var a=document.createElement('a');a.className='btn wa';a.target='_blank';a.rel='noopener';a.textContent='Ask if cleaning or tilt help is available';
 a.href='https://wa.me/'+root.dataset.wa+'?text='+encodeURIComponent('Assalam o Alaikum, is a qualified panel-cleaning or winter-tilt provider available? City: '+city.value+'. Solar: '+k+' kWp. Soiling assumption: '+s+'%. Modeled Nov–Jan: '+number(r.winterClean)+' kWh.');out.appendChild(a);out.hidden=false;
});
})();

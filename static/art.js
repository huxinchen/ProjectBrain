'use strict';
const glyph={
 projects:'<rect x="3" y="3" width="7" height="7" rx="1.4"/><rect x="14" y="3" width="7" height="7" rx="1.4"/><rect x="3" y="14" width="7" height="7" rx="1.4"/><rect x="14" y="14" width="7" height="7" rx="1.4"/>',
 files:'<path d="M3 18V6a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2ZM3 10h18"/>',
 folder:'<path d="M3 18V6a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v1H7L4 19a1.9 1.9 0 0 1-1-1Zm1 1h15l3-9h-3"/>',
 match:'<path d="M10 5c.9 5.4 2.6 7 8 8-5.4 1-7.1 2.6-8 8-.9-5.4-2.6-7-8-8 5.4-1 7.1-2.6 8-8ZM19 2v6m-3-3h6m-3 12v4m-2-2h4"/>',
 dups:'<rect x="8" y="8" width="13" height="13" rx="2.5"/><path d="M15.8 5V4.5a2 2 0 0 0-2-2H5a2.5 2.5 0 0 0-2.5 2.6v8.7a2 2 0 0 0 2 2H5"/>',
 versions:'<path d="M4 10a8.5 8.5 0 1 1 1 7M3 4v6h6m3-2v5l3 1.8"/>',
 settings:'<circle cx="12" cy="12" r="3.2"/><path d="m10 2-.6 2-2.1 1.2-2.1-.4-2.4 4.1 1.5 1.6v3L2.8 15l2.4 4.2 2.1-.5L9.4 20l.6 2h4l.6-2 2.1-1.3 2.1.5 2.4-4.2-1.5-1.5v-3l1.5-1.6-2.4-4.1-2.1.4L14.6 4 14 2z"/>',
 plus:'<path d="M5 12h14M12 5v14"/>',more:'<path d="m6 9 6 6 6-6"/>',next:'<path d="m9 6 6 6-6 6"/>',back:'<path d="m15 6-6 6 6 6"/>',
 search:'<circle cx="10.5" cy="10.5" r="7.3"/><path d="m16 16 5.5 5.5"/>',
 star:'<path d="m12 2.3 3.1 6.2 6.8 1-4.9 4.8 1.2 6.9-6.2-3.3-6.2 3.3L7 14.3 2.1 9.5l6.8-1z"/>',
 list:'<path d="M9 5h12M9 12h12M9 19h12M3 5h1M3 12h1M3 19h1"/>',
 sort:'<path d="M4 6h10M4 12h7M4 18h4m10-13v14m-3-3 3 3 3-3"/>',
 git:'<path d="M9 21v-3.6c-3.5.9-3.8-1.5-5-2m11 6v-3.7c0-1-.2-1.5-.7-2 3.5-.4 6.1-1.8 6.1-6.1 0-1.3-.4-2.5-1.2-3.3.3-1.2.3-2.3-.2-3.8-1 0-2.9.7-4 1.6a12.6 12.6 0 0 0-6 0C7.7 3.2 6.1 2.5 5 2.5a6.8 6.8 0 0 0-.2 3.8 5 5 0 0 0-1.2 3.3c0 4.3 2.6 5.7 6.1 6.1-.5.5-.7 1-.7 2"/>',
 exit:'<path d="M12 2v10m-6-7a9 9 0 1 0 12 0"/>',
 info:'<circle cx="12" cy="12" r="9.5"/><path d="M12 11v5m0-9v.5"/>',
 shield:'<path d="m12 2 8 3v6q0 7.3-8 11-8-3.7-8-11V5zM8.5 12l2.5 2.4 4.5-5"/>',
 local:'<rect x="2.5" y="4" width="19" height="13" rx="2"/><path d="M8 21h8m-4-4v4"/>',
 close:'<path d="m6 6 12 12m0-12L6 18"/>',copy:'<rect x="8" y="9" width="12" height="12" rx="2"/><path d="M15 5V3H3v12h2"/>',
 doc:'<path d="M6 2h8l5 5v15H5V2zm8 0v6h5M9 12h6m-6 4h5"/>',image:'<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 16-5-5L6 21"/>',
 code:'<path d="m7 7-5 5 5 5m10-10 5 5-5 5M14 3l-4 18"/>',media:'<rect x="2" y="4" width="20" height="16" rx="3"/><path d="m10 8 6 4-6 4z"/>',
 package:'<path d="m12 2 9 5v10l-9 5-9-5V7zM3 7l9 5 9-5m-9 5v10M7.5 4.5l9 5"/>',refresh:'<path d="M4 10a8.5 8.5 0 0 1 15-4l2 3m0-6v6h-6M20 14a8.5 8.5 0 0 1-15 4l-2-3m0 6v-6h6"/>',
 globe:'<circle cx="12" cy="12" r="9.5"/><ellipse cx="12" cy="12" rx="4.2" ry="9.5"/><path d="M3 12h18"/>',open:'<path d="M14 3h7v7m0-7-10 10m-1-8H4v15h15v-6"/>',check:'<path d="m4 12 5 5L20 6"/>',
 book:'<path d="M12 6q-4-3-10-2v15q5-1 10 2 5-3 10-2V4q-6-1-10 2v15"/>',
 filter:'<path d="M3 7h4m4 0h10M3 17h10m4 0h4"/><circle cx="9" cy="7" r="2"/><circle cx="15" cy="17" r="2"/>',
 card:'<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18m-12 0v10"/>',menu:'<path d="M4 6h16M4 12h16M4 18h16"/>',
 arrow:'<path d="M4 12h16m-7-7 7 7-7 7"/>',layers:'<path d="m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5"/>'
};
function icon(name,size=18){
 return '<svg aria-hidden="true" class="ic" width="'+size+'" height="'+size+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">'+(glyph[name]||glyph.doc)+'</svg>';
}
const colors={
 box:['#eeeaff','#ddd6ff','#9986f5','#6041da','#3829a0'],
 shuttle:['#dff7ed','#c8eddb','#51c29e','#16896d','#106252'],
 receipt:['#e6f2ff','#d4e6ff','#75affc','#3474e7','#254ea6'],
 scan:['#ffefe0','#ffe4c5','#ffa25c','#e36521','#aa4718'],
 picture:['#ffe9f2','#f8d7eb','#f283bb','#ca4490','#8e2667'],
 pulse:['#def6fa','#d1eaf6','#5ec9d9','#218cb2','#145c87']
};
const drawings={
 box:'<path fill="@3" d="m-35-15 34 15v37l-34-17z"/><path fill="@2" d="m-1 0 34-15v35L-1 37Z"/><path d="m-35-15 34-16 34 16L-1 2z" fill="white"/><path fill="@4" d="m-35-15 34-16L33-15-1-2z"/><path fill="@3" d="M-1-31 33-15-1-2Z"/><path fill="white" d="M-35-15-49-5l35 17L-1 2zm34 17 14 10L47-5 33-15Z"/><path fill="@2" d="m-35-15-7-10 34-15 7 9z"/><path fill="white" d="m-1-16 1-21m-9 9 9-9 9 9" stroke="white" stroke-width="3.4"/><path d="m-28 6 13 6m-13 0 8 4" stroke="@2" stroke-width="2.5"/><path d="m34 23 14 14" stroke="@4" stroke-width="8"/><circle cx="24" cy="13" r="17" fill="@0" stroke="@4" stroke-width="4"/><circle cx="24" cy="13" r="13" fill="white"/><path d="m17 13 5 5 9-10" stroke="@3" stroke-width="3.6" fill="none"/>',
 shuttle:'<g transform="rotate(41) translate(1 -1)"><path d="M-31-27Q-24-42-16-35-10-44 0-38 11-44 17-35 25-41 31-27L13 21h-26Z" fill="white" stroke="@2" stroke-width="1.2"/><path d="M-28-20 26-22l-13 43h-26Z" fill="@0"/><g fill="none" stroke="@2" stroke-width="2"><path d="m-29-24 17 45m-4-54 9 52M0-36V20m16-53L7 19m23-45L12 19M-25-14q27 6 49 0M-21-4q20 6 42 0M-17 7Q0 11 17 7"/></g><path d="M-15 16H15v10c0 20-30 20-30 0Z" fill="white"/><path d="M-15 26q3 16 20 13C-10 45-17 35-15 26" fill="@2"/><path d="M-15 16Q0 19 15 16v7q-15 3-30 0Z" fill="@4"/></g><path d="M0 31Q47 7 51-14M28 25l12-9m-73-30 17-13m-30 32 5-5" stroke="@3" stroke-width="2.3" fill="none"/>',
 receipt:'<g transform="rotate(-9)"><rect x="-34" y="-27" width="53" height="63" rx="6" fill="@2"/><path d="M-25-34q0-5 5-5h46q4 0 4 5v66l-7-5-7 5-6-5-7 5-7-5-7 5-7-5-7 5Z" fill="white"/><rect x="-16" y="-28" width="17" height="12" rx="2" fill="@3"/><path d="M9-27h12m-12 6h9M-15-8h35m-35 8h17m10 0h9m-36 8h15m10 0h10m-34 9H8" fill="none" stroke="@2" stroke-width="3.1"/></g><circle cx="25" cy="19" r="19" fill="@3"/><path stroke="white" stroke-width="4.6" d="m16 19 6 6 12-13" fill="none"/>',
 scan:'<rect x="-39" y="-29" width="74" height="57" rx="8" fill="white"/><rect x="-33" y="-23" width="62" height="45" rx="4" fill="@1"/><path d="M-33 13-12-10 2 5 13-6 29 11v11h-62z" fill="@2"/><path d="M-15 22 9-4l20 15v11Z" fill="@3"/><circle cx="5" cy="-13" r="5" fill="white"/><path stroke="@4" d="M-44-18v-16h17m-17 49v18h17m51-67h16v16m0 36v15H24" stroke-width="3" fill="none"/><rect x="-21" y="-17" width="46" height="32" fill="none" stroke="@4" stroke-width="1.8" stroke-dasharray="4 3"/><path fill="@4" d="m17 7 23 10-10 3 8 11-6 4-7-12-7 7Z" stroke="white" stroke-width="2"/>',
 picture:'<g transform="rotate(-15)"><rect x="-39" y="-27" width="62" height="53" rx="5" fill="@3"/><rect x="-35" y="-23" width="54" height="39" rx="3" fill="@2"/></g><g transform="rotate(10) translate(8 0)"><rect x="-30" y="-28" width="65" height="59" rx="6" fill="white"/><rect x="-25" y="-23" width="55" height="42" rx="3" fill="@1"/><circle cx="15" cy="-11" r="7" fill="@2"/><path d="m-25 8 16-17 27 28h-43" fill="@3"/><path d="M-7 19 9 1q5-5 9 0L30 12v7Z" fill="@2"/><path stroke="@1" stroke-width="3" d="M-21 25H0"/></g>',
 pulse:'<rect x="-42" y="-29" width="84" height="60" rx="7" fill="@2"/><rect x="-42" y="-33" width="84" height="59" rx="6" fill="white"/><path d="M-42-25q0-8 6-8h72q6 0 6 8v6h-84Z" fill="@4"/><path d="M-34-26h.2m5 0h.2m5 0h.2" stroke="white" stroke-width="2.6"/><path d="M-33 8 -24 2 -16 6 -4-9 8 10l10-8h12" fill="none" stroke="@3" stroke-width="3"/><path d="M-32 16H5" stroke="@1" stroke-width="3"/><circle cx="28" cy="16" r="16" fill="@3"/><path d="m22 17 4 4 9-10" fill="none" stroke="white" stroke-width="3.2"/>',
 generic:'<g transform="rotate(-8)"><path fill="@3" d="M-38-17q0-8 8-8h19l10 8h29q7 0 7 7v34h-73Z"/><rect x="-30" y="-11" width="57" height="35" rx="3" fill="@1"/><path d="m-38 24 6-26q1-5 6-5h62q6 0 4 6l-7 27q-1 5-6 5h-59q-7 0-6-7" fill="white"/><g transform="translate(2 11)" stroke="@3" fill="none" stroke-width="3"><path d="m-9-5-6 6 6 6M8-5l6 6-6 6M3-9l-6 19"/></g></g>'
};
function art(p){
 const keys=Object.keys(colors), key=p.art||keys[parseInt(p.id.slice(0,5),16)%keys.length], c=colors[key];
 const kind=p.art||(p.topics.includes('sport')?'shuttle':p.topics.includes('ocr')?'receipt':p.topics.includes('product')?'box':p.topics.includes('annotation')?'scan':p.topics.includes('vision')?'picture':p.topics.includes('data')?'pulse':'generic');
 return ('<div class="cover" style="--tint:@0;--tone:@1;--mid:@2;--dark:@3"><svg class="drawing" viewBox="-100 -55 200 110" fill="none" aria-hidden="true" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="0" cy="40" rx="44" ry="4" fill="@3" opacity=".11"/><g stroke="@3" stroke-width="1.7" opacity=".7"><path d="M-61-24v9m-4.5-4.5h9M53 10v6m-3-3h6M-45 21v4m-2-2h4"/><circle cx="45" cy="-29" r="2.5"/></g><g class="shape">'+drawings[kind]+'</g></svg></div>').replace(/@(\d)/g,(_,i)=>c[i]);
}

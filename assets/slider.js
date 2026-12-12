(function(){
var reduce=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
document.querySelectorAll('.slider').forEach(function(s){
 var t=s.querySelector('.sl-track'),timer=null,hold=0;
 function step(){var c=t.querySelector('.sl-card');return c?c.getBoundingClientRect().width+14:300;}
 function next(){if(t.scrollLeft+t.clientWidth>=t.scrollWidth-8){t.scrollTo({left:0,behavior:'smooth'});}else{t.scrollBy({left:step(),behavior:'smooth'});}}
 function prev(){if(t.scrollLeft<=4){t.scrollTo({left:t.scrollWidth,behavior:'smooth'});}else{t.scrollBy({left:-step(),behavior:'smooth'});}}
 function pause(){hold=Date.now()+6000;}
 s.querySelector('.sl-next').addEventListener('click',function(){pause();next();});
 s.querySelector('.sl-prev').addEventListener('click',function(){pause();prev();});
 ['pointerdown','touchstart','wheel','focusin'].forEach(function(e){t.addEventListener(e,pause,{passive:true});});
 s.addEventListener('mouseenter',function(){hold=Infinity;});
 s.addEventListener('mouseleave',function(){hold=Date.now()+1500;});
 if(!reduce){timer=setInterval(function(){if(Date.now()>hold&&!document.hidden)next();},3500);}
});
})();

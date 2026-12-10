(()=>{
const config=__CONFIG__;
const texts=[];const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let node;
while(node=walker.nextNode()){if(node.parentElement.closest('script,style,.language-bar'))continue;const original=node.nodeValue,key=original.trim();if(Object.prototype.hasOwnProperty.call(config.text,key))texts.push({node,original,key});}
const attrs=[];for(const element of document.querySelectorAll('[alt],[aria-label],[title]')){if(element.closest('.language-bar'))continue;for(const name of ['alt','aria-label','title']){const original=element.getAttribute(name);if(original&&Object.prototype.hasOwnProperty.call(config.text,original))attrs.push({element,name,original});}}
const buttons=[...document.querySelectorAll('[data-language]')];let current=config.primary;
function setLanguage(next,preserve=true){if(![config.primary,config.secondary].includes(next))return;let anchor=null,fraction=0;if(preserve){for(const section of document.querySelectorAll('.cover-wrap,.page')){if(section.getBoundingClientRect().top<=110)anchor=section;else break;}if(anchor){const r=anchor.getBoundingClientRect();fraction=Math.max(0,Math.min(1,(110-r.top)/Math.max(1,r.height)));}}
const translated=next===config.secondary;for(const item of texts)item.node.nodeValue=translated?item.original.replace(item.key,config.text[item.key]):item.original;for(const item of attrs)item.element.setAttribute(item.name,translated?config.text[item.original]:item.original);
current=next;document.documentElement.lang=next;document.title=translated?config.titleSecondary:config.titlePrimary;buttons.forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.language===next)));try{localStorage.setItem('annual-footprints-reading-language',next);}catch(error){}
if(preserve&&anchor)window.scrollTo({top:Math.max(0,anchor.getBoundingClientRect().top+scrollY+fraction*anchor.getBoundingClientRect().height-110),behavior:'instant'});
}
buttons.forEach(b=>b.addEventListener('click',()=>setLanguage(b.dataset.language)));
let initial=config.primary;try{const requested=new URLSearchParams(location.search).get('lang'),saved=localStorage.getItem('annual-footprints-reading-language');initial=[config.primary,config.secondary].includes(requested)?requested:[config.primary,config.secondary].includes(saved)?saved:initial;}catch(error){}
setLanguage(initial,false);
})();

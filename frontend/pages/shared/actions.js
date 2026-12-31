(function(){
  const api = { state: {}, emit: function(name, detail){ document.dispatchEvent(new CustomEvent(name,{detail:detail||{},bubbles:true,composed:true})); } };
  try{ window.TKShared = api; }catch(e){}
  try{ if(typeof tk!=='undefined'&&tk) tk.shared=api; }catch(e){}
})();

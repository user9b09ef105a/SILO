(() => {
  const overview=document.getElementById('profile-overview-content'), professional=document.getElementById('professional-profile');
  if(!overview||!professional)return;
  const links=[...document.querySelectorAll('[data-profile-view]')];
  const nav=links[0]?.closest('nav');if(!nav)return;
  nav.classList.add('professional-switch');
  function sync(){const active=location.hash==='#professional-profile'?'professional':'overview';overview.hidden=active!=='overview';professional.hidden=active!=='professional';links.forEach(a=>{if(a.dataset.profileView===active)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')})}
  window.addEventListener('hashchange',()=>{sync();if(location.hash==='#profile-projects')document.getElementById('profile-projects')?.scrollIntoView();});sync();
})();

/* Shared authentication helpers for login and the future dashboard. */
(() => {
  'use strict';
  const preference = 'gg-remember';
  const storage = {
    getItem(key) { return sessionStorage.getItem(key) ?? localStorage.getItem(key); },
    setItem(key, value) {
      const remember = sessionStorage.getItem(preference) === 'yes' ||
        (sessionStorage.getItem(preference) === null && localStorage.getItem(key) !== null);
      const target = remember ? localStorage : sessionStorage;
      const other = remember ? sessionStorage : localStorage;
      other.removeItem(key);
      target.setItem(key, value);
    },
    removeItem(key) { sessionStorage.removeItem(key); localStorage.removeItem(key); }
  };
  let clientPromise;
  function client() {
    if (!clientPromise) clientPromise = (async () => {
      if (!window.supabase?.createClient) throw new Error('Authentication could not load. Check your internet connection and reload.');
      const response = await fetch('/api/auth/config', {cache:'no-store'});
      if (!response.ok) throw new Error('Unable to connect to Green Guardian.');
      const config = await response.json();
      if (!config.supabase_url || !config.supabase_publishable_key) throw new Error('Sign-in is temporarily unavailable.');
      return window.supabase.createClient(config.supabase_url, config.supabase_publishable_key, {
        auth:{storage, storageKey:'gg-auth-session', persistSession:true, autoRefreshToken:true, detectSessionInUrl:true}
      });
    })().catch(error => { clientPromise = undefined; throw error; });
    return clientPromise;
  }
  async function session() {
    const sb = await client();
    const {data,error} = await sb.auth.getSession();
    if (error) throw error;
    return data.session;
  }
  async function api(path, options = {}) {
    const current = await session();
    if (!current) throw new Error('Please sign in to continue.');
    const headers = new Headers(options.headers || {});
    headers.set('Authorization', `Bearer ${current.access_token}`);
    return fetch(path, {...options,headers,cache:'no-store'});
  }
  async function logout() {
    const sb = await client();
    const {error} = await sb.auth.signOut();
    if (error) throw error;
    sessionStorage.removeItem(preference);
    location.replace('/login.html');
  }
  window.GGAuth = {client,session,api,logout};
  const form = document.getElementById('auth-form');
  if (!form) return;
  const $ = id => document.getElementById(id);
  let signup = false, busy = false, ready = false;
  function message(text, error = false) {
    const el = $('auth-message');
    el.textContent = text; el.hidden = !text; el.classList.toggle('error',error);
  }
  function mode(next) {
    signup = next;
    $('form-title').textContent = signup ? 'Create your account' : 'Welcome back';
    $('form-subtitle').textContent = signup ? 'Start managing your greenhouse' : 'Sign in to manage your greenhouse';
    $('name-field').hidden = !signup; $('confirm-field').hidden = !signup;
    $('remember-field').hidden = signup;
    for (const id of ['full-name','confirm-password']) { $(id).disabled = !signup; $(id).required = signup; }
    $('password').autocomplete = signup ? 'new-password' : 'current-password';
    $('password').minLength = signup ? 8 : 1;
    $('submit-button').textContent = signup ? 'Create account' : 'Sign in';
    $('switch-prompt').textContent = signup ? 'Already have an account?' : "Don't have an account?";
    $('switch-mode').textContent = signup ? 'Sign in' : 'Sign up';
    $('password').value = ''; $('confirm-password').value = ''; message('');
  }
  function setBusy(value) { busy=value; $('submit-button').disabled=value || !ready; $('switch-mode').disabled=value; }
  async function enterDashboard() {
    const response = await api('/api/zones');
    if (!response.ok) throw new Error(response.status===503 ? 'Sign-in service temporarily unavailable. Try again.' : 'Unable to verify your session. Please sign in again.');
    location.replace('/');
  }
  function friendly(error) {
    const text = String(error?.message || '');
    if (/invalid login credentials/i.test(text)) return 'Email or password is incorrect.';
    if (/email not confirmed/i.test(text)) return 'Please confirm your email before signing in.';
    if (/rate limit|too many/i.test(text)) return 'Too many attempts. Please try again later.';
    if (/fetch|network/i.test(text)) return 'Unable to connect. Check your internet connection.';
    return text || 'Something went wrong. Please try again.';
  }
  $('switch-mode').addEventListener('click',()=>{if(!busy)mode(!signup);});
  document.querySelectorAll('.password-toggle').forEach(button=>button.addEventListener('click',()=>{
    const input=$(button.dataset.target); const visible=input.type==='password';
    input.type=visible?'text':'password'; button.textContent=visible?'Hide':'Show';
    button.setAttribute('aria-pressed',String(visible)); button.setAttribute('aria-label',visible?'Hide password':'Show password');
  }));
  form.addEventListener('submit',async event=>{
    event.preventDefault(); if(busy || !ready)return;
    message('');
    const email=$('email').value.trim(), password=$('password').value;
    if(signup && (!$('full-name').value.trim() || password!==$('confirm-password').value)) {message('Enter your full name and make sure your passwords match.',true);return;}
    setBusy(true);
    try {
      const sb=await client();
      sessionStorage.setItem(preference,!signup && $('remember').checked?'yes':'no');
      if(signup){
        const {data,error}=await sb.auth.signUp({email,password,options:{data:{full_name:$('full-name').value.trim()},emailRedirectTo:location.origin+'/login.html'}});
        if(error)throw error;
        if(data.session) await enterDashboard();
        else {mode(false);message('Check your email for a confirmation link, then sign in.');}
      }else{
        const {error}=await sb.auth.signInWithPassword({email,password});
        if(error)throw error;
        await enterDashboard();
      }
    }catch(error){message(friendly(error),true);}finally{setBusy(false);}
  });
  (async()=>{
    try{
      await client(); ready=true;
      if(await session()) await enterDashboard();
      else if(new URLSearchParams(location.hash.slice(1)).has('error')) message('The confirmation link could not be used. Please sign in or request a new link.',true);
    }catch(error){message(friendly(error),true);}finally{setBusy(false);}
  })();
})();

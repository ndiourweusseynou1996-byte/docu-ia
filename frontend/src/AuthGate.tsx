import { FormEvent, ReactNode, useEffect, useState } from 'react';
import { supabase } from './lib/supabase';
import { LockKeyhole, Mail, UserRound, Sparkles } from 'lucide-react';

export default function AuthGate({ children }: { children: ReactNode }) {
  const [sessionReady, setSessionReady] = useState(false);
  const [session, setSession] = useState<any>(null);
  const [mode, setMode] = useState<'signin'|'signup'|'reset'|'update'>('signin');
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      setSession(data.session);
      setSessionReady(true);
    });
    const { data: listener } = supabase.auth.onAuthStateChange((event, nextSession) => {
      if (event === 'PASSWORD_RECOVERY') { setMode('update'); setError(''); setMessage(''); }
      setSession(nextSession);
      setSessionReady(true);
    });
    return () => listener.subscription.unsubscribe();
  }, []);

  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true); setError(''); setMessage('');
    try {
      if (mode === 'signup') {
        const { data, error } = await supabase.auth.signUp({
          email: email.trim(),
          password,
          options: { data: { first_name: firstName.trim(), last_name: lastName.trim() } }
        });
        if (error) throw error;
        if (!data.session) setMessage('Compte créé. Consultez votre boîte mail pour confirmer votre adresse avant de vous connecter.');
      } else if (mode === 'reset') {
        const { error } = await supabase.auth.resetPasswordForEmail(email.trim(), {
          redirectTo: window.location.origin
        });
        if (error) throw error;
        setMessage('Si cette adresse est associée à un compte, un lien de réinitialisation vient de lui être envoyé.');
      } else if (mode === 'update') {
        const { error } = await supabase.auth.updateUser({ password });
        if (error) throw error;
        await supabase.auth.signOut();
        setPassword('');
        setMode('signin');
        setMessage('Votre mot de passe a été modifié. Vous pouvez maintenant vous connecter.');
      } else {
        const { error } = await supabase.auth.signInWithPassword({ email: email.trim(), password });
        if (error) throw error;
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Une erreur est survenue. Réessayez.');
    } finally { setBusy(false); }
  }

  if (!sessionReady) return <div className="auth-loading">DOCU’IA · Vérification de votre session…</div>;
  if (session && mode !== 'update') return <div className="authenticated-shell">
    <div className="account-bar"><span><UserRound/> {session.user.user_metadata?.first_name || session.user.email} {session.user.user_metadata?.last_name || ''}</span><button onClick={async()=>{await supabase.auth.signOut();}}>Déconnexion</button></div>
    {children}
  </div>;

  return <main className="auth-screen">
    <section className="auth-card">
      <div className="auth-brand"><span><Sparkles/></span><div>DOCU<span>’IA</span><small>STUDIO DOCUMENTAIRE</small></div></div>
      <p className="auth-kicker">VOTRE ESPACE DOCUMENTAIRE PRIVÉ</p>
      <h1>{mode==='signup'?'Créer votre compte':mode==='reset'?'Réinitialiser le mot de passe':mode==='update'?'Choisir un nouveau mot de passe':'Bienvenue sur DOCU’IA'}</h1>
      <p className="auth-subtitle">{mode==='signup'?'Inscrivez-vous gratuitement pour accéder à vos outils et à votre espace personnel.':mode==='reset'?'Indiquez votre adresse e-mail pour recevoir un lien sécurisé.':mode==='update'?'Choisissez un nouveau mot de passe sécurisé pour votre compte.':'Connectez-vous pour retrouver vos documents et vos outils.'}</p>
      <form onSubmit={submit}>
        {mode==='signup'&&<div className="auth-name-row">
          <label>Prénom<input required autoComplete="given-name" value={firstName} onChange={e=>setFirstName(e.target.value)} placeholder="Votre prénom"/></label>
          <label>Nom<input required autoComplete="family-name" value={lastName} onChange={e=>setLastName(e.target.value)} placeholder="Votre nom"/></label>
        </div>}
        {mode!=='update'&&<label>Adresse e-mail<span className="auth-input"><Mail/><input required type="email" autoComplete="email" value={email} onChange={e=>setEmail(e.target.value)} placeholder="vous@exemple.com"/></span></label>}
        {mode!=='reset'&&<label>{mode==='update'?'Nouveau mot de passe':'Mot de passe'}<span className="auth-input"><LockKeyhole/><input required minLength={8} type="password" autoComplete={mode==='signup'||mode==='update'?'new-password':'current-password'} value={password} onChange={e=>setPassword(e.target.value)} placeholder="8 caractères minimum"/></span></label>}
        {error&&<p className="auth-error">{error}</p>}{message&&<p className="auth-message">{message}</p>}
        <button className="auth-submit" disabled={busy}>{busy?'Veuillez patienter…':mode==='signup'?'Créer mon compte':mode==='reset'?'Envoyer le lien':mode==='update'?'Modifier le mot de passe':'Se connecter'}</button>
      </form>
      <div className="auth-links">
        {mode==='signin'?<><button onClick={()=>{setMode('signup');setError('');setMessage('');}}>Créer un compte</button><button onClick={()=>{setMode('reset');setError('');setMessage('');}}>Mot de passe oublié ?</button></>:<button onClick={()=>{setMode('signin');setError('');setMessage('');}}>Retour à la connexion</button>}
      </div>
      <small className="auth-privacy">Vos documents et votre historique sont réservés à votre compte.</small>
    </section>
  </main>;
}

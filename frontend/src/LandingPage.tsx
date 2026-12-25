import { ArrowRight, FileText, FileUp, Mic, ShieldCheck, Sparkles, WandSparkles, Download, LockKeyhole } from 'lucide-react';

const features = [
  { icon: FileText, title: 'Rédaction documentaire', text: 'Préparez des lettres administratives, rapports, comptes rendus, discours, projets, CV et synthèses.' },
  { icon: Mic, title: 'Transcription audio', text: 'Transformez vos enregistrements audio en texte exploitable pour faciliter votre travail.' },
  { icon: WandSparkles, title: 'Amélioration de documents', text: 'Clarifiez, reformulez et structurez vos contenus avec une rédaction plus professionnelle.' },
  { icon: Download, title: 'Export Word et PDF', text: 'Téléchargez vos documents dans des formats pratiques pour les modifier, partager ou imprimer.' },
];

export default function LandingPage() {
  return <main className="public-page">
    <header className="public-header">
      <a className="public-brand" href="/" aria-label="DOCU’IA, accueil">
        <span className="public-logo"><Sparkles /></span>
        <span>DOCU<span className="public-accent">’IA</span><small>STUDIO DOCUMENTAIRE</small></span>
      </a>
      <nav className="public-nav" aria-label="Navigation principale">
        <a href="#fonctionnalites">Fonctionnalités</a>
        <a href="#comment-ca-marche">Comment ça marche</a>
        <a className="public-login" href="/#connexion">Se connecter <ArrowRight /></a>
      </nav>
    </header>

    <section className="public-hero">
      <div className="public-hero-copy">
        <p className="public-eyebrow"><Sparkles /> L’ASSISTANT DOCUMENTAIRE INTELLIGENT</p>
        <h1>Vos documents, <span>plus simples</span> à créer.</h1>
        <p className="public-lead">DOCU’IA vous accompagne pour rédiger, améliorer et organiser vos documents, transcrire vos audios et exporter vos fichiers en Word ou PDF.</p>
        <div className="public-actions">
          <a className="public-primary" href="/#connexion">Accéder à DOCU’IA <ArrowRight /></a>
          <a className="public-secondary" href="#fonctionnalites">Découvrir les outils</a>
        </div>
        <p className="public-note"><LockKeyhole /> Votre espace personnel est protégé par connexion.</p>
      </div>
      <div className="public-visual" aria-label="Aperçu illustratif des outils documentaires">
        <div className="public-glow"></div>
        <div className="public-doc public-doc-back"><span className="public-doc-icon"><FileUp /></span><b>Transcription audio</b><i></i><i></i><i className="short"></i></div>
        <div className="public-doc public-doc-front"><span className="public-doc-icon"><FileText /></span><b>Document professionnel</b><small>Votre contenu, mieux structuré</small><i></i><i></i><i></i><i className="short"></i><span className="public-doc-tag">DOCX · PDF</span></div>
      </div>
    </section>

    <section className="public-trust">
      <span><ShieldCheck /> Un espace documentaire personnel</span>
      <span><FileText /> Plusieurs types de documents</span>
      <span><Download /> Export Word et PDF</span>
    </section>

    <section className="public-section" id="fonctionnalites">
      <div className="public-section-heading">
        <p className="public-eyebrow">LES OUTILS DOCU’IA</p>
        <h2>Tout le nécessaire pour vos travaux documentaires.</h2>
        <p>Gagnez du temps dans la préparation de vos contenus et retrouvez vos documents dans votre espace privé.</p>
      </div>
      <div className="public-features">
        {features.map(({icon:Icon,title,text}) => <article className="public-feature" key={title}>
          <span className="public-feature-icon"><Icon /></span><h3>{title}</h3><p>{text}</p>
        </article>)}
      </div>
    </section>

    <section className="public-how" id="comment-ca-marche">
      <div><p className="public-eyebrow">UNE UTILISATION SIMPLE</p><h2>De votre idée à votre document.</h2></div>
      <ol>
        <li><b>Connectez-vous</b><span>Accédez à votre espace personnel ou créez un compte.</span></li>
        <li><b>Choisissez votre outil</b><span>Rédigez un document, améliorez un texte ou transcrivez un audio.</span></li>
        <li><b>Exportez et conservez</b><span>Téléchargez votre fichier Word ou PDF et retrouvez votre historique.</span></li>
      </ol>
    </section>

    <section className="public-cta">
      <div><p className="public-eyebrow">PRÊT À COMMENCER ?</p><h2>Entrez dans votre espace DOCU’IA.</h2><p>Retrouvez vos outils et votre bibliothèque documentaire personnelle.</p></div>
      <a className="public-primary" href="/#connexion">Commencer <ArrowRight /></a>
    </section>

    <footer className="public-footer"><a className="public-brand" href="/"><span className="public-logo"><Sparkles /></span><span>DOCU<span className="public-accent">’IA</span><small>STUDIO DOCUMENTAIRE</small></span></a><span>© {new Date().getFullYear()} DOCU’IA · Assistant documentaire intelligent</span><a href="/#connexion">Accéder à mon compte</a></footer>
  </main>;
}

# Architecture initiale de DOCU’IA

## Objectif
DOCU’IA est un espace documentaire intelligent pour importer, organiser, créer et transformer des documents, avec assistance IA et transcription audio.

## Architecture hybride
- Frontend : React + TypeScript + Vite pour le Web, avec une future application mobile Expo.
- Backend : API Python avec FastAPI.
- IA : fournisseur configurable côté serveur ; aucune clé secrète dans le frontend ou dans Git.
- Documents : traitement serveur, validation des formats et limites de taille à définir.
- Audio : transcription via un service configurable, après choix du fournisseur.

## Principes de sécurité
1. Ne jamais exposer de clé API dans le navigateur.
2. Valider les fichiers importés et limiter leur taille.
3. Protéger les documents privés et prévoir authentification et autorisations avant production.
4. Séparer les modules IA, documents et audio.

## État actuel
Le dépôt contient le squelette initial et une interface de démonstration. L’import est local au navigateur : aucun fichier n’est encore envoyé au serveur. IA, export Word/PDF, authentification et transcription restent à implémenter.

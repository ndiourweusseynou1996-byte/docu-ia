# DOCU’IA

Assistant intelligent de création documentaire.

## Fonctionnalités du projet

- Bibliothèque locale de documents dans le navigateur (IndexedDB).
- Génération de documents via l’API OpenAI Responses.
- Transcription de fichiers audio via l’API Audio Transcriptions.
- Interface responsive React + Vite.

## Architecture

- `frontend/` : application web React.
- `backend/` : API FastAPI. La clé OpenAI reste exclusivement dans les variables d’environnement du serveur.

## Configuration du serveur API sur Render

Créer un nouveau service **Web Service** à partir du même dépôt GitHub :

- Runtime : Python 3
- Root Directory : `backend`
- Build Command : `pip install -r requirements.txt`
- Start Command : `uvicorn main:app --host 0.0.0.0 --port $PORT`

Variables d’environnement à ajouter dans le service backend :

- `OPENAI_API_KEY` : clé API OpenAI privée (ne jamais la mettre dans GitHub ni dans le frontend).
- `FRONTEND_ORIGINS` : `https://docu-ia.onrender.com`
- `OPENAI_TEXT_MODEL` : `gpt-6-luna` (modèle économique par défaut ; modifiable).
- `OPENAI_AUDIO_MODEL` : `gpt-transcribe` (valeur par défaut du code).

Après le déploiement du backend, copier son URL Render (par exemple `https://docu-ia-api.onrender.com`) puis l’ajouter dans le service frontend comme variable d’environnement :

- `VITE_API_BASE_URL` : URL publique du backend, sans barre oblique finale.

Redéployer ensuite le frontend pour que Vite intègre cette variable.

## Limites et sécurité

- La génération et la transcription nécessitent une clé API valide et un compte API avec facturation/crédit activé. Les appels peuvent être payants selon les tarifs du fournisseur.
- Les fichiers audio sont limités à 25 Mo par requête.
- Les documents importés dans la bibliothèque actuelle sont stockés localement dans le navigateur de l’appareil. Ils ne sont pas synchronisés dans le cloud.
- Ne jamais publier une clé API dans le dépôt GitHub, dans le code frontend, dans une capture d’écran ou dans un message public.
- La transcription automatique doit être relue, en particulier pour les noms propres, chiffres, langues mélangées et enregistrements bruyants.


## Comptes et bibliothèque privée DOCU’IA

La branche `feature/supabase-auth` prépare l’authentification Supabase par e-mail et mot de passe, la confirmation d’adresse, la récupération du mot de passe et une bibliothèque privée par compte.

- Les métadonnées des fichiers sont enregistrées dans `public.documents`.
- Les fichiers sont placés dans le bucket privé `user-documents`, sous un dossier correspondant à l’identifiant de l’utilisateur.
- Les politiques RLS et Storage limitent la lecture, l’ajout et la suppression aux fichiers du compte connecté.
- Les anciens fichiers IndexedDB du navigateur sont transférés vers la bibliothèque privée lors de la première connexion, puis retirés du stockage local uniquement après transfert réussi.
- Les documents générés, les transcriptions et les exports Word/PDF sont ajoutés à l’historique privé.
- Les préférences de signature et de logo sont isolées par compte sur l’appareil.

Variables frontend requises sur Render : `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY` et `VITE_API_BASE_URL`. Utiliser uniquement la clé publique publishable dans le frontend ; ne jamais exposer une clé `secret` ou `service_role`.

Cette branche reste une branche de préparation : vérifier le résultat du workflow de build et effectuer des tests fonctionnels avant toute fusion dans `main` ou tout déploiement en production.

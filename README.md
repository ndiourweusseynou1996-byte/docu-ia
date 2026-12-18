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

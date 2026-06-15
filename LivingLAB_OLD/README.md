# LivingLAB — Plateforme Living Lab (MVP)

Ce dépôt contient une plateforme **Living Lab** orientée terrain (agriculteurs) + recherche (chercheurs), construite en **MVP** :
- côté **backend** : API Django + DRF + JWT
- côté **frontend** : Next.js (App Router) + TypeScript + Tailwind

L’objectif du MVP est de :
- permettre aux **agriculteurs** de rejoindre une **expérimentation** et d’envoyer des **observations terrain** (photo/audio/texte)
- permettre aux **chercheurs** de créer des expérimentations et de répondre via **feedback**
- assurer une UX simple, mobile-first, avec états vides et messages clairs

---

## 1) Architecture

### Backend (Django)
- Dossier : `backend/`
- Stack : Django + Django REST Framework + SimpleJWT + django-cors-headers
- Média : upload de fichiers (observations) servi via `/media/` en mode `DEBUG`

### Frontend (Next.js)
- Dossier : `frontend/`
- Stack : Next.js (App Router) + TypeScript + Tailwind + `next-pwa`
- Auth : tokens stockés en localStorage :
  - `pal_access`
  - `pal_refresh`

---

## 2) Rôles & navigation

Rôles utilisateurs supportés :
- `FARMER`
- `RESEARCHER`
- `ADMIN`
- `CONTENT_CREATOR` (présent dans le modèle, pas exploité dans l’UX MVP)

Redirections (fallback) après login :
- `FARMER` → `/dashboard`
- `RESEARCHER` → `/researcher`
- `ADMIN` → `/admin`

Support du paramètre `next` :
- `/login?next=/observations` → après login, redirection vers `next` (si commence par `/`)

---

## 3) Fonctionnalités implémentées (MVP)

### A) Protection des routes (frontend)
- Composant : `frontend/src/components/AuthGate.tsx`
- Comportements :
  - si non connecté → redirection vers `/login?next=...`
  - vérification du rôle (si `allowedRoles` fourni)
  - écran “Vérification…” pendant le chargement (évite le flash)
  - si token invalide → `logout()` + retour `/login`

Routes protégées (exemples) :
- `/dashboard` : `FARMER` only
- `/researcher` : `RESEARCHER` only
- `/admin` : `ADMIN` only
- `/observations`, `/experiments`, `/formations`, `/notifications` : authentification requise

### B) Navigation globale
- Composant : `frontend/src/components/Navbar.tsx`
- Desktop : header classique
- Mobile : **navbar sticky en bas** (boutons larges + icônes)
- Layout : padding bas pour éviter que la bottom-nav masque le contenu (`frontend/src/app/layout.tsx`)

### C) Module “Experiments”
#### Backend
- Modèles : `backend/experiments/models.py`
  - `Experiment` (MVP) : `title`, `description`, `protocol`, `created_by`, `created_at`
  - `Participation` : `user`, `experiment`, `joined_at` + unicité (user, experiment)
- API : `backend/experiments/views.py`
  - `GET /api/experiments/` : liste
  - `POST /api/experiments/` : création (chercheur)
  - `POST /api/experiments/{id}/join/` : participation (agriculteur)

#### Frontend
- Page : `frontend/src/app/experiments/page.tsx`
  - liste des tests
  - bouton “Participer” **très visible** (FARMER)
  - message après clic : “Tu participes maintenant à ce test.”
  - état vide intelligent : “Aucune expérimentation disponible”
  - micro-guidage : “Choisis un test et participe…”

### D) Module “Observations” (terrain)
#### Backend
- Modèle : `backend/observations/models.py`
  - `Observation` liée à `Experiment` (FK, optionnel)
- Serializer : `backend/observations/serializers.py` (inclut `file_url`)
- API : `backend/observations/views.py`
  - `GET /api/observations/`
  - `POST /api/observations/` (multipart)
  - filtrage : un `FARMER` ne voit que ses observations

#### Frontend
- Page : `frontend/src/app/observations/page.tsx`
  - action principale **📸** dominante
  - texte simple : “Prends une photo de ton champ”
  - preview après sélection : image/audio
  - message succès : “Observation envoyée.”
  - états vides : “Aucune observation pour le moment / Commence par envoyer une photo”
  - select expérimentation (optionnel) + état vide “Aucune expérimentation disponible”

### E) Module “Feedback” (boucle Living Lab)
#### Backend
- Modèle : `backend/feedback/models.py`
  - `Feedback` : `observation`, `researcher`, `comment`, `created_at`
- API : `backend/feedback/views.py`
  - `POST /api/feedback/` (RESEARCHER only)
  - `GET /api/feedback/{observation_id}/` (auth ; farmer limité à ses observations)

#### Frontend
- Les feedbacks sont affichés côté farmer sous chaque observation.
- UX : bloc mis en évidence (fond coloré léger) + label “Réponse du chercheur” + badge “Nouveau” si récent.

### F) Dashboards
- Farmer : `frontend/src/app/dashboard/page.tsx`
  - onboarding implicite :
    - “1. Choisir une expérimentation”
    - “2. Envoyer une observation”
    - “3. Recevoir une réponse”
  - gros boutons (mobile-first)
- Researcher : `frontend/src/app/researcher/page.tsx`
  - liste “Mes expérimentations” + bouton “Créer une expérimentation”
- Create experiment : `frontend/src/app/researcher/create-experiment/page.tsx`
  - form simple (title/description/protocol)

---

## 4) Endpoints API (résumé)

Auth :
- `POST /api/auth/register/`
- `POST /api/auth/login/`
- `GET /api/auth/me/`

Experiments :
- `GET /api/experiments/`
- `POST /api/experiments/`
- `POST /api/experiments/{id}/join/`

Observations :
- `GET /api/observations/`
- `POST /api/observations/`

Feedback :
- `POST /api/feedback/`
- `GET /api/feedback/{observation_id}/`

---

## 5) Lancer le projet en local (Windows)

### Backend
1) Ouvrir un terminal dans `backend/`
2) Activer le venv (si présent) :
   - `\.venv\Scripts\Activate.ps1`
3) Migrations :
   - `python manage.py migrate`
4) Démarrer l’API :
   - local uniquement : `python manage.py runserver`
   - accès via IP LAN : `python manage.py runserver 0.0.0.0:8000`

### Frontend
1) Ouvrir un terminal dans `frontend/`
2) Installer : `npm install`
3) Démarrer : `npm run dev`

---

## 6) Notes “dev LAN” (accès via IP, ex. téléphone)

Quand tu ouvres l’app via `http://192.168.x.x:3000`, il faut :
- **Next dev** : autoriser l’origine HMR via `allowedDevOrigins` dans `frontend/next.config.ts`
- **Django** : `ALLOWED_HOSTS` et `CORS_ALLOWED_ORIGINS` doivent inclure l’IP LAN (ex: `192.168.1.178`)
- **Django** doit écouter sur `0.0.0.0:8000`
- **Frontend** : si `NEXT_PUBLIC_API_BASE_URL` n’est pas défini, `frontend/src/lib/api.ts` utilise `window.location.hostname` comme host fallback (`http://<hostname>:8000`)

---

## 7) Choix MVP / principes

- Pas de logique avancée de refresh token côté frontend (MVP)
- Pas de SSR complexifié
- Pas de nouvelles features backend demandées : uniquement UX côté frontend
- UX mobile-first : boutons plus gros, spacing, messages courts, états vides explicites

---

## 8) Où continuer (idées simples, sans complexifier)

- Harmoniser encore les micro-textes (ton/phrases) sur toutes les pages
- Ajouter une petite page `/` côté backend (healthcheck) si besoin (optionnel)
- Ajouter 1-2 composants UI réutilisables (Alert/EmptyState) pour éviter duplication (optionnel)

---

## 9) Repères fichiers importants

Backend :
- `backend/pal_backend/settings.py` (CORS, ALLOWED_HOSTS, MEDIA)
- `backend/pal_backend/urls.py` (routes API)
- `backend/users/` (custom user + roles)
- `backend/experiments/`, `backend/observations/`, `backend/feedback/`

Frontend :
- `frontend/src/context/AuthContext.tsx`
- `frontend/src/components/AuthGate.tsx`
- `frontend/src/components/Navbar.tsx`
- `frontend/src/lib/api.ts`
- Pages App Router : `frontend/src/app/*`

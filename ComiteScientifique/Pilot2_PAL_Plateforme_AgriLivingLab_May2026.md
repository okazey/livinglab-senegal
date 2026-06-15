# Pilot 2 — PAL · Plateforme AgriLivingLab
**Comité Scientifique — Mai 2026**
*i2cat — The Internet Research Centre*

Soutenu par : ACCD | Fondation i2CAT | FDSUT | Living Labs Sénégal

---

## Plateforme AgriLivingLab (PAL) : Pilote Numérique du Réseau National

> Application web et mobile de collecte participative, d'expérimentation agricole et de feedback chercheur — conforme au Référentiel National des Living Labs au Sénégal.

---

## Vue d'ensemble

### Le Contexte
- Réseau national Living Labs Sénégal (FDSUT × i2CAT)
- Cycle pilote : Ndangalma, Diourbel — Mai 2026
- Aligné sur le Référentiel National v1.0

### Le Défi
- Boucle agriculteur → chercheur fragmentée et lente
- Terrain sans connectivité permanente
- Données de terrain non structurées, non exploitables

### La Solution
- Application web mobile-first (PWA)
- Backend API Django · Frontend Next.js
- Cycle complet : expérimentation → observation → feedback

### L'Impact Attendu
- Réduction du délai terrain → chercheur à < 7 jours
- Données exploitables dès le premier cycle
- Modèle reproductible pour les 5 sites du réseau

---

## Le Défi — La Boucle Brisée du Terrain

L'agriculteur observe, le chercheur analyse — mais ils ne se parlent pas.

Trois fractures structurelles :

| Fracture | Description |
|---|---|
| **Fracture de collecte** | Les observations terrain sont orales, éphémères et non tracées. Aucune base de données exploitable ne se constitue. |
| **Fracture de retour** | Le chercheur n'a aucun canal structuré pour répondre à l'agriculteur. Le feedback met des semaines ou n'arrive jamais. |
| **Fracture de coordination** | Les expérimentations sont lancées sans protocole partagé. Les participants ne savent pas à quelle expérimentation rattacher leurs observations. |

---

## Objectifs PAL — Les Quatre Piliers

**Objectif Principal :** Outiller le cycle d'innovation du Living Lab avec une plateforme numérique légère, accessible hors-ligne, et conforme au Référentiel National.

### Coordination des Expérimentations
Chaque chercheur crée et publie ses expérimentations avec titre, description et protocole. Les agriculteurs s'inscrivent et reçoivent un cadre clair pour leurs observations.

### Collecte Terrain Structurée
Photo, audio ou texte : l'agriculteur soumet ses observations depuis son téléphone, avec ou sans connexion. Les données sont structurées, géolocalisables et rattachées à une expérimentation.

### Feedback Chercheur Rapide
Le chercheur accède à toutes les observations de ses expérimentations et répond directement depuis sa console. L'agriculteur reçoit la réponse dans son fil d'observations.

### Autonomie et Résilience Numérique
PWA installable sur mobile d'entrée de gamme. Interface en français, architecture offline-first, synchronisation automatique au retour du réseau.

---

## Architecture Centrée sur l'Utilisateur

> **Faire circuler la connaissance entre le chercheur et l'agriculteur — dans les deux sens.**

Trois rôles au centre du dispositif, chacun avec son espace dédié :

| Rôle | Espace | Actions principales |
|---|---|---|
| **FARMER** (Agriculteur) | `/dashboard` · `/observations` · `/experiments` | Rejoindre une expérimentation, soumettre une observation (photo/audio/texte), consulter le feedback du chercheur |
| **RESEARCHER** (Chercheur) | `/researcher` · `/researcher/create-experiment` | Créer une expérimentation avec protocole, consulter les observations, écrire du feedback |
| **ADMIN** | `/admin` | Gestion de la plateforme, supervision du réseau |

### Le Cycle Complet en 5 Étapes

```mermaid
flowchart LR
    E1["🧪 Chercheur\ncréé l'expérimentation"]
    E2["🌾 Agriculteur\nrejoint l'expérimentation"]
    E3["📸 Agriculteur\nsoumet une observation\n(photo · audio · texte)"]
    E4["🔬 Chercheur\nlit et répond\n(feedback)"]
    E5["👩‍🌾 Agriculteur\nreçoit la réponse\n+ badge 'Nouveau'"]

    E1 --> E2 --> E3 --> E4 --> E5
    E5 -->|"Nouvelle observation"| E3

    style E1 fill:#cce5ff,stroke:#004085
    style E2 fill:#d4edda,stroke:#28a745
    style E3 fill:#fff3cd,stroke:#856404
    style E4 fill:#e2d9f3,stroke:#6f42c1
    style E5 fill:#d1ecf1,stroke:#0c5460
```

---

## Architecture Technique

L'application repose sur une architecture découplée en deux zones communicantes via API REST :

### Zone 1 — Backend API (Django)

| Composant | Technologie | Rôle |
|---|---|---|
| Framework | Django 6.0.4 + DRF | API REST, authentification, permissions |
| Authentification | SimpleJWT | Tokens JWT (access 60 min · refresh 7 jours) |
| Base de données | SQLite → PostgreSQL (prod) | Stockage des données |
| Médias | FileField → `/media/observations/` | Stockage des fichiers uploadés |
| CORS | django-cors-headers | Accès cross-origin frontend ↔ backend |

**Modèles de données :**

```mermaid
erDiagram
    USER {
        int id
        string username
        string email
        string role
        string phone
        string language
        string location
    }
    EXPERIMENT {
        int id
        string title
        text description
        text protocol
        int created_by
        datetime created_at
    }
    PARTICIPATION {
        int id
        int user
        int experiment
        datetime joined_at
    }
    OBSERVATION {
        int id
        int user
        int experiment
        string type
        file file
        text description
        string geo_location
        datetime created_at
    }
    FEEDBACK {
        int id
        int observation
        int researcher
        text comment
        datetime created_at
    }

    USER ||--o{ EXPERIMENT : "creates"
    USER ||--o{ PARTICIPATION : "joins"
    EXPERIMENT ||--o{ PARTICIPATION : "has"
    USER ||--o{ OBSERVATION : "submits"
    EXPERIMENT ||--o{ OBSERVATION : "contains"
    OBSERVATION ||--o{ FEEDBACK : "receives"
    USER ||--o{ FEEDBACK : "writes"
```

### Zone 2 — Frontend PWA (Next.js)

| Composant | Technologie | Rôle |
|---|---|---|
| Framework | Next.js 16 (App Router) | Routage, SSR optionnel, pages |
| UI | React 19 + Tailwind CSS 4 | Composants, styles utilitaires |
| PWA | next-pwa | Installable sur mobile, cache offline |
| Auth | Context API + localStorage | Gestion des tokens JWT côté client |
| API | Fetch wrapper (`api.ts`) | Appels authentifiés au backend |

---

## Endpoints API — Référence Complète

### Authentification

| Méthode | Endpoint | Accès | Description |
|---|---|---|---|
| POST | `/api/auth/register/` | Public | Créer un compte (username, password, role) |
| POST | `/api/auth/login/` | Public | Obtenir les tokens JWT |
| POST | `/api/auth/refresh/` | Public | Renouveler le token d'accès |
| GET | `/api/auth/me/` | Authentifié | Profil de l'utilisateur connecté |

### Expérimentations

| Méthode | Endpoint | Accès | Description |
|---|---|---|---|
| GET | `/api/experiments/` | Authentifié | Liste toutes les expérimentations |
| POST | `/api/experiments/` | RESEARCHER | Crée une nouvelle expérimentation |
| GET | `/api/experiments/{id}/` | Authentifié | Détail d'une expérimentation |
| POST | `/api/experiments/{id}/join/` | FARMER | Rejoindre une expérimentation |

### Observations

| Méthode | Endpoint | Accès | Description |
|---|---|---|---|
| GET | `/api/observations/` | Authentifié | Liste les observations (FARMER : les siennes ; autres : toutes) |
| POST | `/api/observations/` | Authentifié | Soumettre une observation (multipart/form-data) |
| GET | `/api/observations/{id}/` | Authentifié | Détail d'une observation |

### Feedback

| Méthode | Endpoint | Accès | Description |
|---|---|---|---|
| POST | `/api/feedback/` | RESEARCHER | Écrire un retour sur une observation |
| GET | `/api/feedback/{observation_id}/` | Authentifié | Lire le feedback d'une observation |

---

## Pages et Parcours Utilisateur

### Parcours Agriculteur

```mermaid
flowchart TD
    A["/login\nConnexion"] --> B["/dashboard\nDashboard agriculteur"]
    B --> C["/experiments\nChoisir une expérimentation"]
    C -->|"Participer"| D["/observations\nSoumettre une observation"]
    D -->|"Photo / Audio / Texte"| E["Observation envoyée"]
    E --> F["Feedback chercheur\nvisible dans la liste\navec badge 'Nouveau'"]
    F --> D
```

### Parcours Chercheur

```mermaid
flowchart TD
    A["/login\nConnexion"] --> B["/researcher\nMes expérimentations"]
    B --> C["/researcher/create-experiment\nCréer une expérimentation"]
    B --> D["Consulter les observations\nde mes expérimentations"]
    D --> E["Écrire un feedback\nsur une observation"]
    E --> F["Feedback envoyé\nvisible par l'agriculteur"]
```

### Tableau des pages

| Page | Route | Rôle(s) | Statut |
|---|---|---|---|
| Accueil | `/` | Public | ✅ Opérationnel |
| Connexion | `/login` | Public | ✅ Opérationnel |
| Inscription | `/register` | Public | ✅ Opérationnel |
| Dashboard agriculteur | `/dashboard` | FARMER | ✅ Opérationnel |
| Expérimentations | `/experiments` | Tous | ✅ Opérationnel |
| Observations | `/observations` | Tous | ✅ Opérationnel |
| Formations | `/formations` | Tous | ⚠️ Données mock |
| Notifications | `/notifications` | Tous | 🔲 Stub |
| Dashboard chercheur | `/researcher` | RESEARCHER | ✅ Opérationnel |
| Créer expérimentation | `/researcher/create-experiment` | RESEARCHER | ✅ Opérationnel |
| Dashboard admin | `/admin` | ADMIN | 🔲 Stub |

---

## Conformité au Référentiel National

La PAL est l'outil numérique de mise en œuvre du Référentiel National des Living Labs au Sénégal (v1.0, FDSUT × i2CAT). Le tableau ci-dessous documente la couverture actuelle :

### Exigences techniques (§7 du Référentiel)

| Exigence | Statut PAL v1.0 | Détail |
|---|---|---|
| Mobile-first | ✅ Implémenté | Interface Tailwind responsive, nav mobile bas d'écran |
| PWA installable | ✅ Implémenté | next-pwa, manifest, service worker |
| Hors-ligne (collecte) | ⚠️ Partiel | PWA cache statique ; sync offline à compléter (Phase 2) |
| Faible bande passante | ✅ Implémenté | Compression images avant envoi, API minimaliste |
| Français | ✅ Implémenté | Interface 100 % en français |
| Wolof | 🔲 Phase 2 | Prévu au Référentiel §7.3 |
| Photo / Audio / Texte | ✅ Implémenté | 3 types d'observations supportés |
| Géolocalisation | ⚠️ Optionnel | Champ `geo_location` disponible, non exposé en UI |
| JWT sécurisé | ✅ Implémenté | SimpleJWT, 60 min access / 7 jours refresh |
| Protection données (CDP) | ⚠️ À documenter | Conforme dans l'esprit ; politique formelle à rédiger |
| Export formats ouverts | 🔲 Phase 2 | API JSON native ; export CSV/GeoJSON à ajouter |
| Interopérabilité API | ✅ Implémenté | API REST documentée, endpoints publics |

### Cycle méthodologique (§6 du Référentiel)

| Phase du Référentiel | Couverture PAL |
|---|---|
| Phase 1 — Diagnostic territorial | 🔲 Hors périmètre numérique (processus terrain) |
| Phase 2 — Co-design | 🔲 Hors périmètre numérique (ateliers participatifs) |
| Phase 3 — Prototypage | ✅ PAL est le prototype validé |
| Phase 4 — Expérimentation terrain | ✅ Flux complet : expérimentation → observation → feedback |
| Phase 5 — Évaluation | ⚠️ Partiel — données collectées ; dashboard d'analyse à construire |
| Phase 6 — Amélioration & Diffusion | ⚠️ En cours — kit de déploiement à documenter |

### Indicateurs de performance (§8 du Référentiel)

La PAL permet de mesurer directement les indicateurs suivants dès le premier cycle :

| KPI (Référentiel §8) | Disponible dans PAL | Source |
|---|---|---|
| Taux de participation active | ✅ | `Participation` model — nb users avec observations |
| Nombre d'expérimentations actives | ✅ | `Experiment` model — count |
| Taux de rétention (3 mois) | ✅ | `Observation.created_at` — requête temporelle |
| Diversité des participants | ⚠️ | Champs `location` et rôle disponibles ; genre à ajouter |
| Complétude des observations | ✅ | Champ `description` + `file` non nuls |
| Géolocalisation renseignée | ✅ | Champ `geo_location` non vide |
| Délai soumission → feedback | ✅ | `Observation.created_at` vs `Feedback.created_at` |

---

## Données Pilote — Cycle Ndangalma Mai 2026

### Paramètres du pilote

| Paramètre | Valeur |
|---|---|
| Site | Ndangalma, région de Diourbel |
| Durée du cycle pilote | 6 semaines (mai – juin 2026) |
| Expérimentation de référence | Compostage et gestion des sols agricoles |
| Chercheur référent | Membre du Comité Scientifique FDSUT |
| Nombre cible d'agriculteurs | 20 – 30 participants (GIE locaux) |
| Méthodes de collecte actives | Photo + Texte (audio en test) |
| Protocole validé par | Comité Scientifique (réf. Acte 24 mai 2024) |

### Objectifs mesurables du pilote

| Objectif | Indicateur | Cible 6 semaines |
|---|---|---|
| Adoption de la plateforme | Nb d'agriculteurs avec ≥ 1 observation envoyée | ≥ 15 sur 30 inscrits |
| Qualité des données | Complétude des observations (description + fichier) | > 70 % |
| Réactivité chercheur | Délai moyen soumission → feedback | < 7 jours |
| Satisfaction terrain | Score déclaré en fin de cycle | > 6/10 |
| Incidents techniques | Observations perdues ou erreurs d'upload | < 10 % |

### Plan de déploiement

```mermaid
gantt
    title Cycle Pilote PAL — Ndangalma Mai–Juin 2026
    dateFormat  YYYY-MM-DD
    section Préparation
    Installation & configuration serveur     :done,    2026-05-01, 7d
    Formation animateurs terrain             :done,    2026-05-05, 5d
    Création comptes FARMER/RESEARCHER       :done,    2026-05-08, 3d
    section Expérimentation
    Lancement expérimentation compostage     :active,  2026-05-12, 1d
    Collecte observations (phase active)     :active,  2026-05-12, 28d
    Feedback chercheur (continu)             :active,  2026-05-15, 25d
    section Évaluation
    Enquête de satisfaction terrain          :         2026-06-05, 5d
    Extraction et analyse des données        :         2026-06-08, 7d
    Rapport Comité Scientifique              :         2026-06-15, 7d
```

---

## Vision de Scalabilité

> **Ndangalma n'est pas la finalité. C'est la preuve de concept.**

La PAL est conçue comme un socle technique reproductible pour l'ensemble du réseau national.

### Les Trois Leviers de Déploiement

| Levier | Description |
|---|---|
| **API ouverte** | Architecture REST documentée, intégrable avec les systèmes ISRA, ANSD et partenaires régionaux. |
| **Déploiement site** | Chaque nouveau Living Lab (Saint-Louis, Kaolack, Ziguinchor…) instancie la même PAL avec sa propre base de données ou un espace isolé sur le serveur central. |
| **Modèle LLS** | La PAL devient l'outil standard du réseau Living Labs Sénégal, formant le socle numérique du Référentiel National. |

### Feuille de Route PAL

| Version | Période | Fonctionnalités clés |
|---|---|---|
| **v1.0** (actuelle) | Mai 2026 | Auth, expérimentations, observations (photo/audio/texte), feedback, PWA |
| **v1.1** | T3 2026 | Interface wolof, export CSV/GeoJSON, tableau de bord KPI chercheur |
| **v1.2** | T4 2026 | Sync offline complète, notifications push, module formations intégré |
| **v2.0** | 2027 | Multi-sites, API ISRA, dashboard admin réseau, module gestion utilisateurs |

---

## Architecture de Déploiement Cible

```mermaid
flowchart TD
    subgraph Internet
        FRONT["Frontend PWA\nNext.js 16\nVercel / VPS"]
        BACK["Backend API\nDjango 6 + DRF\nVPS Sénégal"]
        DB["Base de données\nPostgreSQL"]
        MEDIA["Stockage médias\nS3 compatible"]
    end

    subgraph Terrain
        MOB1["📱 Téléphone agriculteur\nMode hors-ligne"]
        MOB2["💻 Tablette chercheur\nConnecté"]
    end

    MOB1 <-->|"Sync quand réseau dispo"| FRONT
    MOB2 <--> FRONT
    FRONT <--> BACK
    BACK <--> DB
    BACK <--> MEDIA
```

---

## Lien avec le Comité Scientifique

Ce pilote est placé sous la supervision du Comité Scientifique constitué le 24 mai 2024 par le Coordonnateur de l'UCG/FDSUT. Les livrables à soumettre au Comité à l'issue du cycle sont :

1. **Rapport de données** — export des observations, taux de participation, délais de feedback
2. **Rapport d'évaluation** — satisfaction terrain, incidents techniques, écarts par rapport aux KPI cibles
3. **Recommandations v1.1** — priorisation des développements futurs basée sur les retours terrain
4. **Fiche de capitalisation** — document de 2 pages prêt à partager avec les autres sites du réseau (Saint-Louis, Kaolack, Ziguinchor)

| Livrable | Responsable | Échéance |
|---|---|---|
| Rapport de données PAL | Équipe technique FDSUT | 22 juin 2026 |
| Rapport d'évaluation terrain | Équipe d'expérimentation | 22 juin 2026 |
| Présentation Comité Scientifique | UCG/FDSUT | Juillet 2026 |
| Fiche de capitalisation réseau | Chercheur référent | Août 2026 |

---

## Contact

**FDSUT — Fonds de Développement du Service Universel des Télécommunications**
Dakar, Sénégal

**i2cat — The Internet Research Centre**
Gran Capità, 2-4 — Nexus I Building, 2nd Floor
08034 Barcelone
Tél. : (+34) 935 532 510

**Référentiel National des Living Labs au Sénégal** — Version 1.0, Mai 2026
**Comité Scientifique** — Président : Karim SY (Jokkolabs)

---

*Ce document constitue le Pilote 2 du programme Living Labs Sénégal, centré sur le déploiement numérique de la Plateforme AgriLivingLab (PAL). Il complète le Pilote 1 (Dangalma — Architecture Hybride Offline-First) en documentant le cycle fonctionnel complet de l'application web disponible à ce jour.*

*Version 1.0 — Mai 2026 — FDSUT × i2CAT*

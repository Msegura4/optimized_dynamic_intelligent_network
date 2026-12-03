# Notes d'architecture ODIN — a traiter avant de coder

Ces notes serviront de base pour affiner les choix d'architecture. Elles ne sont pas definitives.

---

## 1. Cas d'utilisation (ce que les utilisateurs veulent faire)

Repertorier les cas d'utilisation avant de choisir une architecture — les modules doivent servir les usages, pas l'inverse.

Exemples identifies :
- Un etudiant interroge la base de connaissance du Cefedem pour nourrir son memoire
- Un etudiant construit sa propre base de connaissance personnelle
- Un utilisateur debat a l'oral en s'appuyant sur les documents du corpus
- (a completer au fur et a mesure)

---

## 2. Diagramme de classes

Produire un diagramme avec une vue generale de toutes les classes de l'application.
Objectif : voir les dependances, identifier les liens trop rigides, reperer ce qui peut etre abstrait.

A faire :
- Lister toutes les classes issues du projet de reference (VectorDB, Agent, AtomicQuestionAgent, RerankingAgent, Rag)
- Ajouter les classes nouvelles d'ODIN (BaseRag, CefedemRag, routes API, etc.)
- Tracer les relations (heritage, composition, dependance)
- Identifier les liens a flexibiliser

---

## 3. Inversion de controle (IoC) et classes abstraites

L'idee : les modules de haut niveau (ex: le RAG) ne doivent pas dependre des modules de bas niveau (ex: ChromaDB).
Les deux doivent dependre d'une abstraction (classe abstraite ou interface).

Exemple concret : `BaseRag` definit le contrat, `CefedemRag` l'implemente.
La couche API appelle `BaseRag` sans savoir quelle implementation est derriere.

A explorer : comment appliquer ce principe a chaque couche du pipeline.

---

## 4. Adapter pattern — pour absorber les variations futures

Quand un projet change de source de donnees ou de technologie (ex: passer de ChromaDB a un graph of knowledge, ou integrer des donnees en temps reel), l'Adapter Pattern permet de ne pas modifier le coeur du systeme.

Principe : creer une classe "adaptateur" qui traduit l'interface d'un composant externe vers l'interface attendue par le systeme.

Cas concrets a anticiper :
- Remplacer la base vectorielle (ChromaDB) par un Knowledge Graph
- Integrer une source de donnees en temps reel (au lieu d'un corpus statique)
- Reutiliser le pipeline Cefedem pour un autre projet avec des contraintes differentes

L'Adapter et le Strategy Pattern sont complementaires : Strategy choisit quel pipeline utiliser, Adapter traduit les composants externes pour s'y brancher.

---

## 5. Architecture modulaire non lineaire

Les modules ne doivent pas etre forcement enchaines de facon lineaire.
Un utilisateur peut avoir besoin de n'activer qu'une partie du pipeline selon son usage.

Modules envisages (a affiner) :
- Module ingestion (chunking, lecture de documents)
- Module interrogation (questions atomiques + retrieval + reranking)
- Module generation (LLM)
- Module base de connaissance (construction par l'utilisateur lui-meme)

La question architecturale : comment relier ces modules de facon flexible ?
Piste a explorer : injection de dependances, composition plutot qu'heritage.

---

## Notes brutes — base de connaissance double

Deux bases de connaissance coexistent dans le systeme :

- **Base generale** : le corpus institutionnel (ex: les memoires du Cefedem). Fixe, geree par l'administrateur.

- **Base personnelle** : chaque utilisateur peut uploader ses propres documents pour construire sa propre base de connaissance.

Ce que la base personnelle permet (exemples) :
- Interroger ses propres documents
- Comparer ses documents avec la base generale
- Faire un resume de ses documents
- Trouver des liens entre ses documents et la base generale

Questions architecturales que ca souleve (a trancher plus tard) :
- Comment stocker les bases personnelles ? (une collection ChromaDB par utilisateur ? un dossier par utilisateur ?)
- Est-ce que la base personnelle utilise le meme pipeline RAG que la base generale ?
- Comment gerer l'authentification / l'isolation entre utilisateurs ?

---

## Methodologie retenue — du cas d'usage a l'architecture

L'architecture ne se choisit pas dans l'abstrait. Elle emerge d'une demarche en 4 etapes :

1. **Cas d'utilisation** (schema fourni par l'utilisateur)
   Partir des scenarios concrets que les utilisateurs veulent accomplir.
   Le schema des cas d'usages est le point de depart — il definit ce que le systeme doit permettre.

2. **Classes necessaires**
   A partir des cas d'utilisation, identifier quelles classes sont necessaires pour les couvrir.
   Chaque responsabilite identifiee devient un candidat a une classe.

3. **Liens entre les classes**
   Une fois les classes posees, tracer les relations entre elles :
   heritage, composition, dependance, association.
   C'est a cette etape que le diagramme de classes prend forme.

4. **Flexibilite entre les classes**
   Pour chaque lien identifie, se poser la question : est-ce que ce lien pourrait changer ?
   Si oui, c'est un point de variation — on y applique un pattern (Strategy, Adapter, IoC...).
   La forme de l'architecture finale emerge de ces choix de flexibilite.

---

## Ordre de traitement

1. Recevoir et analyser le schema des cas d'utilisation
2. Lister les classes necessaires
3. Produire le diagramme de classes
4. Identifier les points de variation et choisir les patterns
5. Coder

# ODIN — Architecture V4

> **Historique**
> - V3 : générateur de RAG par fiche `RagProfile` + `RagFactory`, deux orchestrateurs (ingestion / interrogation), recherche hybride vecteur ∥ graphe.
> - **V4 (30/11/2026)** : la recherche vectorielle devient le socle obligatoire de chaque base ; le graphe devient **une option par base** (générale et personnelle), réglée dans la fiche. `GraphStore` partagé et cloisonné par `kb_id`. Ajout d'une partie « Évolutions futures ».
> - Version précédente du fichier conservée dans `ARCHITECTURE_v2_archive.md`.

---

## Qu'est-ce qu'ODIN ?

ODIN (Optimized Dynamic Intelligent Network) est un **générateur de RAG** (Retrieval-Augmented Generation) hybride multi-agent.
Il ne s'agit pas d'un assistant personnel généraliste, mais d'un système capable de créer des assistants de recherche spécialisés, chacun ancré dans une base de connaissances documentaire précise.

Le premier cas d'usage est un RAG pour le Cefedem AURA de Lyon : permettre à un utilisateur d'interroger la culture de l'écrit du centre (mémoires, travaux de recherche) pour nourrir ses propres recherches ou débattre à l'oral.

## Objectif technique

Construire un RAG hybride multi-agent, réutilisable et extensible, où chaque nouvelle base de connaissance peut être branchée sans modifier le cœur du système. Le déploiement est agnostique : web, plugin Moodle ou local.

## Cas d'utilisation

| Acteur | Cas d'usage |
|---|---|
| Admin | Indexer un corpus (texte, image, schéma) |
| User | Trouver des références documentaires (base générale + KB personnelle) |
| User | Faire un résumé d'un ensemble d'articles |
| User | Créer / alimenter sa KB personnelle (upload de docs, persistée, multimodale) |
| User | Comparer / Analyser (entre les bases, et entre les bases et ce que dit l'utilisateur) |

---

## Les trois niveaux de lecture

| Niveau | Question | Réponse | Patterns |
|---|---|---|---|
| 1 · Générateur de RAG | Comment ODIN crée un RAG spécialisé ? | Une fiche `RagProfile` (YAML) décrit le RAG ; `RagFactory` la lit et construit les deux orchestrateurs. **Nouveau RAG = nouvelle fiche, pas de code.** | Factory, IoC |
| 2 · Fonctionnement d'un RAG | Comment un RAG construit sa base puis répond ? | `IngestionOrchestrator` construit la base, `QueryOrchestrator` l'interroge. Étapes fixes, réglages venus de la fiche. | Template Method, Strategy |
| 3 · Modularité technique | Comment changer de technologie sans tout casser ? | Chaque technologie externe est derrière un adaptateur. Chaque nouvelle brique devient une option de configuration pour tous les RAG. | Adapter |

---

## La fiche RagProfile (V4)

```yaml
# cefedem.yaml — 1 fiche = 1 RAG spécialisé
organisation: cefedem-aura
system_prompt: prompts/cefedem_system.txt
ontology: ontologies/cefedem.yaml
chunking: overlap            # overlap (défaut) | paragraph | dual
graph_depth: 2

knowledge_bases:
  general:
    corpus: corpus/memoires/
    graph: full              # none (défaut) | full
  personal:
    graph: none              # none (défaut) | full
```

**Règles V4**
- La recherche **vectorielle est toujours active** sur les deux bases : c'est le socle.
- Le **graphe est une option par base** (`graph: none | full`), `none` par défaut. Une fiche qui ne précise rien donne un RAG vectoriel pur.
- Toutes les combinaisons sont valides :

| Générale | Perso | Usage |
|---|---|---|
| `none` | `none` | RAG vectoriel simple (défaut, démarrage rapide) |
| `full` | `none` | GraphRAG sur le corpus, KB perso en vectoriel |
| `full` | `full` | Le maximum : comparaisons structurelles entre corpus et documents perso |
| `none` | `full` | Possible mais peu utile |

> ⚠️ `personal.graph: full` envoie **l'intégralité** des documents perso au LLM pour l'extraction d'entités. Avec `none`, seuls les extraits retrouvés sont transmis, au moment de l'interrogation.

---

## Diagramme de classes

```
NOTATION
──────▷  hérite de
  ◆──    composition (possède et gère le cycle de vie)
 ----▷   dépendance (utilise temporairement)
[F] Factory   [IoC] Inversion of Control   [TM] Template Method
[S] Strategy  [A] Adapter                  🤖 hérite d'Agent = appelle un LLM
★  nouveauté V4
```

### Générateur de RAG

```
┌──────────────────────┐      get(rag_id)     ┌───────────────────────────┐
│ ApiController  [IoC] │ ───────────────────▷ │ RagFactory      [F][IoC]  │
│ + endpoints          │                      │ + build(profile)          │
│ appelle ask()/ingest │                      │ ----▷ RagProfile (lit)    │
└──────────────────────┘                      │ «crée» IngestionOrch.     │
                                              │ «crée» QueryOrchestrator  │
                                              │ «crée» KnowledgeBases     │
                                              │   + leur KbConfig      ★  │
                                              │ valide la fiche        ★  │
                                              └───────────────────────────┘

«config» RagProfile (.yaml)
  organisation, system_prompt, ontology, chunking, graph_depth
  knowledge_bases.general.graph    ★  none | full
  knowledge_bases.personal.graph   ★  none | full

Agent  (+ client LLM, + read_file())
  ──▷ VLMProcessor 🤖, EntityExtractor 🤖, AtomicQuestionAgent 🤖, RerankingAgent 🤖
```

### Ingestion

```
┌──────────────────────────────────────────┐
│ IngestionOrchestrator               [TM] │
│ + ingest(document, target_kb)            │
│ ◆── DocumentChunker                 [S]  │  chevauchement (défaut), choisi dans la fiche
│ ◆── VLMProcessor 🤖                 [A]  │  si image
│ ◆── GraphIndexingStrategy        [S] ★   │  une par KB, injectée par RagFactory
│ ----▷ KnowledgeBase (écrit)              │
└──────────────────────────────────────────┘

«abstract» GraphIndexingStrategy  ★            [S]
  + index_graph(chunks, kb)
        ──▷ NoGraphStrategy     (graph: none)  → ne fait rien
        ──▷ FullGraphStrategy   (graph: full)
                ----▷ EntityExtractor 🤖  [A]  extraction entités + relations (suit l'Ontology)
                ----▷ EntityLinker     ★       résolution : entité existante ou nouvelle

EntityLinker  ★   (n'hérite PAS d'Agent : pas de LLM)
  + resolve(entity) → id existant | nouveau
  nom canonique + alias, similarité d'embedding en secours
  relie une entité perso à un nœud général existant (lecture seule sur la générale)
```

### Base de connaissance

```
┌────────────────────────────────────────────┐
│ «abstract» KnowledgeBase             [IoC] │
│ + kb_id                               ★    │  "general" | "perso_<user_id>"
│ + config : KbConfig                   ★    │
│ + index(document)   {abstract}             │
│ + retrieve(question) {abstract}            │
│ ◆── VectorDB      [A]  (toujours)          │  une collection Chroma par KB
│ ◆── GraphStore    [A]  (0..1, si graph=full) ★
└──────────────────┬─────────────────────────┘
        ──▷ GeneralKnowledgeBase    corpus de l'admin
        ──▷ PersonalKnowledgeBase   par utilisateur, lecture seule sur la générale

KbConfig  ★   (données)
  + graph : none | full

GraphStore  [A]   ★ partagé entre toutes les KB, cloisonné par kb_id
  entités, relations, liens chunk ↔ entité, liens entité perso → entité générale
  chaque nœud / lien porte son kb_id

Ontology  [A]
  vocabulaire du domaine (types, relations, hiérarchie : compositeur ⊂ musicien)
  ----▷ utilisée par EntityExtractor, AtomicQuestionAgent, GraphRetriever
```

### Interrogation et génération

```
┌──────────────────────────────────────────┐
│ QueryOrchestrator                   [TM] │
│ + ask(question, user_id)                 │
│ ◆── AtomicQuestionAgent 🤖               │  questions atomiques + entités typées
│ ◆── HybridRetriever                      │
│ ◆── RerankingAgent 🤖                    │
│ génère la réponse (LLM)                  │
└──────────────────────────────────────────┘

HybridRetriever
  + retrieve(questions, entities, kbs=[générale, perso_user])   ★
  pour chaque KB :
    ◆── VectorRetriever  → toujours
    ◆── GraphRetriever   → seulement si kb.config.graph == full   ★
  quota de résultats par KB avant fusion                         ★
  chaque chunk porte sa source : générale | perso                ★

VectorRetriever ----▷ KnowledgeBase   ★ (et non plus VectorDB directement)
GraphRetriever  ----▷ KnowledgeBase   ★ (et non plus GraphStore directement)
  + traverse(entities, depth, kb_ids)   filtre sur les kb_id autorisés
```

---

## Flux

### Flux 0 — Créer un RAG spécialisé

1. L'admin écrit une fiche `RagProfile` (ex. `cefedem.yaml`).
2. `RagFactory` **valide la fiche**, crée les `KnowledgeBase` avec leur `KbConfig`, injecte la bonne `GraphIndexingStrategy` pour chacune, et construit les deux orchestrateurs.
3. Le corpus est indexé (flux 1).
4. Le RAG répond aux questions (flux 2).

### Flux 1 — Ingestion

1. **Réception**
   - `IngestionOrchestrator` reçoit le fichier et la KB cible (générale pour l'admin, perso pour un utilisateur).
   - Si image → `VLMProcessor` le convertit en texte.
2. **Traitement**
   - `DocumentChunker` découpe en chunks (stratégie de la fiche).
   - Embedding des chunks (**toujours**).
   - `GraphIndexingStrategy` de la KB cible :
     - `none` → rien ;
     - `full` → `EntityExtractor` extrait entités + relations selon l'`Ontology`, puis `EntityLinker` résout chaque entité (existante ou nouvelle).
3. **Stockage**
   - Chunks + embeddings → `VectorDB` (collection de la KB).
   - Si `full` : entités, relations, liens chunk ↔ entité → `GraphStore`, avec le `kb_id` de la KB.
   - Métadonnée de chaque chunk : mode de graphe utilisé lors de son indexation (pour gérer un changement de fiche).

### Flux 2 — Réponse à une question

1. **Réception**
   - `ApiController` reçoit la question et demande le RAG à `RagFactory`.
   - `AtomicQuestionAgent` (un seul appel LLM) produit les questions atomiques et les entités typées selon l'`Ontology`.
2. **Retrieval** (sur la KB générale + la KB perso de l'utilisateur)
   - `HybridRetriever` lance en parallèle, pour chaque KB :
     - `VectorRetriever` : questions → similarité → chunks (toujours) ;
     - `GraphRetriever` : entités → nœuds → 2 hops, en raisonnant avec l'`Ontology` (seulement si `graph: full`).
   - Quota par KB, puis `RerankingAgent` fusionne et filtre. **Chaque chunk garde sa source** (générale | perso).
3. **Génération**
   - `QueryOrchestrator` construit le prompt avec les chunks retenus et leur source.
   - Le LLM génère une réponse qui distingue « ce que dit le corpus » et « ce que disent tes documents », avec les sources.
   - Retour via `ApiController`.

---

## Décisions techniques

| Décision | Choix retenu | Options en réserve (à tester, modifier, débattre…) |
|---|---|---|
| **Niveau 1 · Générateur** | | |
| Création d'un RAG spécialisé | Par fiche `RagProfile` (YAML), sans code | Une sous-classe par RAG (`BaseRag` → `CefedemRag`, comme en v1) ; interface d'admin pour éditer les fiches |
| Organisation (client) | Simple champ `organisation` dans la fiche | Classe `Organisation` qui possède ses RAG et sa KB générale (multi-client) |
| Mode de déploiement | Agnostique | Web, plugin Moodle, local |
| **Niveau 2 · Fonctionnement d'un RAG** | | |
| Modularité au niveau des tâches | Étapes fixes dans chaque orchestrateur (Template Method) | Étapes optionnelles activables dans la fiche (ex. `pre_processing: [ocr, traduction]`) |
| Stratégie de chunking | Chevauchement | Par paragraphe, granularité double |
| **Recherche dans les KB** ★ | Vectorielle toujours active ; graphe optionnel par KB dans la fiche (`graph: none \| full`, défaut `none`) | — |
| **Graphe de la KB personnelle** ★ | `none` ou `full` selon la fiche | `linked` : rattacher les chunks perso aux entités déjà présentes dans la base générale, sans LLM (moins coûteux, quasi immédiat, aucun envoi du document complet à l'API, mais ignore les concepts absents du corpus) ; variante pour la base générale : rattachement direct à l'`Ontology` |
| **Cloisonnement des KB** ★ | `GraphStore` partagé, cloisonné par `kb_id` ; une collection Chroma par KB | Une instance de `GraphStore` par KB |
| Points d'entrée du graphe | Entités extraites par `AtomicQuestionAgent` (sortie double, même appel LLM) | Partir des chunks de la recherche vectorielle ; similarité question ↔ entités ; requête Cypher générée par LLM |
| Ordre recherche vecteurs / graphe | En parallèle, fusion par `RerankingAgent` | Séquentiel : la traversée part des chunks trouvés par similarité |
| **Fusion multi-KB** ★ | Quota par KB avant reranking ; source étiquetée jusqu'à la génération | Pondération par KB réglable dans la fiche |
| Correspondance des entités | Nom canonique + alias à l'ingestion, similarité en secours (`EntityLinker`) | Correspondance exacte seule ; liaison à une base externe (ex. Wikidata) |
| Profondeur de traversée du graphe | 2 hops (défaut), réglable dans la fiche | 1, 3+ |
| Résultats du graphe | Chunks liés aux entités atteintes + chemin en une ligne de contexte | Triplets textuels seuls ; sous-graphe résumé par un LLM |
| Reranking | Par LLM (`RerankingAgent`) | Modèle de reranking dédié (cross-encoder) |
| Ontologie | Par domaine, propre au corpus, référencée dans la fiche | Ontologie existante du domaine musical (ex. DOREMUS) ; une ontologie par RAG |
| Isolation des KB | KB personnelle ne nourrit jamais KB générale | Partage volontaire : l'utilisateur propose un document à l'admin |
| **Niveau 3 · Modularité technique** | | |
| Modèle d'embedding | `distiluse-base-multilingual-cased-v2` (fixe) | Modèle choisi dans la fiche (voir Évolutions futures) |

---

## Patterns utilisés

| Pattern | Où |
|---|---|
| **Factory** | `RagFactory` |
| **IoC** | `ApiController` → `RagFactory` ; `RagFactory` injecte KB, `KbConfig`, stratégies, ontologie, réglages ; `KnowledgeBase` abstraite ; retrievers dépendants de `KnowledgeBase` ★ |
| **Template Method** | `IngestionOrchestrator.ingest()`, `QueryOrchestrator.ask()` |
| **Strategy** | `DocumentChunker` ; `GraphIndexingStrategy` (`NoGraphStrategy` / `FullGraphStrategy`) ★ |
| **Adapter** | `VectorDB`, `GraphStore`, `VLMProcessor`, `EntityExtractor`, `Ontology` |

---

## Modules

- **Ingestion** : `IngestionOrchestrator`, `DocumentChunker`, `VLMProcessor`, `EntityExtractor`, `GraphIndexingStrategy` ★, `EntityLinker` ★
- **Interrogation** : `AtomicQuestionAgent`, `HybridRetriever`, `VectorRetriever`, `GraphRetriever`, `RerankingAgent`
- **Génération** : `QueryOrchestrator`
- **Base de connaissance** : `KnowledgeBase`, `GeneralKnowledgeBase`, `PersonalKnowledgeBase`, `KbConfig` ★, `VectorDB`, `GraphStore`, `Ontology`
- **Générateur de RAG** : `RagProfile`, `RagFactory`, `Agent`
- **Hors module** (backend ↔ frontend) : `ApiController`

---

## Évolutions futures

### 1. `DomainAdvisorAgent` — veille sur les modèles d'embedding et les ontologies

**Rôle** : pour un RAG donné, surveiller et proposer les meilleurs modèles d'embedding et les ontologies disponibles selon son domaine d'activité (musique, pédagogie, droit, santé…).

**Ce qu'il fait**
1. **Lit la fiche du RAG** : domaine, langue du corpus, ontologie actuelle, modèle d'embedding actuel.
2. **Fait la veille** sur des sources de référence : classements de modèles d'embedding (ex. MTEB, en particulier pour le français), dépôts de modèles, répertoires d'ontologies (ex. DOREMUS pour la musique).
3. **Évalue sur le corpus réel** : compare les modèles candidats sur un échantillon du corpus avec un jeu de questions de test, plutôt que de se fier aux seuls classements généraux.
4. **Propose, ne décide pas** : produit un rapport et une proposition de modification de la fiche (diff YAML). L'admin valide.

**Où il se place** : module Générateur de RAG. Il hérite d'`Agent` 🤖. Il intervient au flux 0 (aide à la rédaction d'une nouvelle fiche) et périodiquement (veille sur les RAG existants).

**Ce que ça suppose dans l'architecture**
- **Rendre le modèle d'embedding configurable** : nouvel adaptateur `EmbeddingModel` [A] et champ `embedding_model` dans la fiche.
- **Versionner les index** : chaque chunk enregistre le modèle d'embedding utilisé ; changer de modèle impose une **réindexation complète** de la KB concernée (les vecteurs de deux modèles ne sont pas comparables).
- **Un jeu de questions de test par RAG** (« golden set »), qui sert aussi à mesurer la qualité du RAG de manière générale.

### 2. Mode `linked` pour la KB personnelle

Voir le tableau des décisions (options en réserve). Ajout possible sans rien casser : une troisième implémentation `LinkedGraphStrategy` de `GraphIndexingStrategy`, qui s'appuie sur `EntityLinker` seul. Intérêt principal : confidentialité (le document perso complet n'est jamais envoyé au LLM à l'ingestion) et rapidité.

---

## Ce qui est repris du projet de référence vu en cours

- La logique de classes et d'héritage : `Agent` est la classe de base de tout module qui appelle un LLM (client LLM, lecture des prompts) ; chaque agent spécialisé en hérite et n'ajoute que sa propre tâche
- `AtomicQuestionAgent` : décomposition des questions complexes
- `RerankingAgent` : filtrage et classement par pertinence
- `VectorDB` : stockage et recherche vectorielle avec ChromaDB
- Modèle d'embedding : `distiluse-base-multilingual-cased-v2` (multilingue, adapté au français)
- Structure des prompts système en fichiers `.txt` séparés

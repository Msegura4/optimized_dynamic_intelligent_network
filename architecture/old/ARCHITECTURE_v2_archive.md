# ODIN — Architecture & Objectif

## Qu'est-ce qu'ODIN ?

ODIN (Optimized Dynamic Intelligent Network) est un générateur de RAG (Retrieval-Augmented Generation).
Il ne s'agit pas d'un assistant personnel généraliste, mais d'un système capable de créer des assistants de recherche spécialisés, chacun ancré dans une base de connaissances documentaire précise.

Le premier cas d'usage est un assistant pour le Cefedem AURA de Lyon : permettre à un utilisateur d'interroger la culture de l'écrit du centre (mémoires, travaux de recherche) pour nourrir ses propres recherches ou débattre à l'oral.

---

## Objectif technique

Construire un GraphRAG hybride multi-agent, réutilisable et extensible, où chaque nouvelle base de connaissance peut être branchée sans modifier le coeur du système. Le déploiement est agnostique : web, plugin Moodle ou local.

---

## Cas d'utilisation

| Acteur | Cas d'usage |
|---|---|
| Admin | Indexer un corpus (texte, image, schéma) |
| User | Trouver des références documentaires (base générale + KB personnelle) |
| User | Faire un résumé d'un ensemble d'articles |
| User | Créer / alimenter sa KB personnelle (upload de docs, persistée, multimodale) |
| User | Comparer / Analyser |

---

## Décisions techniques

| Décision | Choix retenu | Options en réserve |
|---|---|---|
| Stratégie de chunking | Chevauchement | Par paragraphe, granularité double |
| Profondeur de traversée du graphe | 2 hops (défaut) | 1, 3+ |
| Mode de déploiement | Agnostique | Web, plugin Moodle, local |
| Isolation des KB | KB personnelle ne nourrit jamais KB générale | — |

---

## Patterns utilisés

| Pattern | Où | Pourquoi |
|---|---|---|
| Strategy | `BaseRag` → `CefedemRag` | Chaque corpus = une stratégie interchangeable |
| IoC | `Routes` → `BaseRag`, `BaseRag` → `KnowledgeBase` | Les couches hautes dépendent d'abstractions |
| Adapter | `VectorDB`, `GraphStore`, `VLMProcessor`, `EntityExtractor` | Absorber les changements de technologie |

---

## Diagramme de classes

```
NOTATION
──────▷  hérite de
  ◆──    composition (possède et gère le cycle de vie)
 ----▷   dépendance (utilise temporairement)
[S]      point Strategy
[A]      point Adapter
[IoC]    point Inversion of Control
```

```
┌─────────────────────────────────────────┐
│                 Agent                   │
│  + client (LLM)                         │
│  + read_file()                          │
└───────────────────┬─────────────────────┘
                    │
        ────────────▷ hérite
        │
        ├── AtomicQuestionAgent
        │     + split_question()
        │
        ├── TranscriptionAgent            [A] peut changer de provider STT
        │     + transcribe(audio)
        │
        ├── VLMProcessor                  [A] peut changer de VLM provider
        │     + process_image()
        │
        ├── EntityExtractor               [A] peut changer de stratégie d'extraction
        │     + extract_entities()
        │
        ├── VectorRetrievalAgent
        │     + retrieve()
        │     ----▷ VectorDB
        │
        ├── GraphRetrievalAgent
        │     + retrieve(depth=2)
        │     ----▷ GraphStore
        │
        ├── RerankingAgent
        │     + filter_sources()
        │
        ├── OrchestratorAgent
        │     + orchestrate()
        │     ◆── VectorRetrievalAgent
        │     ◆── GraphRetrievalAgent
        │     ◆── RerankingAgent
        │
        └── BaseRag                       [IoC] Routes dépend de cette abstraction
              + ask()  ← abstraite        [S]  chaque stratégie hérite d'ici
              ◆── AtomicQuestionAgent
              ◆── OrchestratorAgent
              ◆── KnowledgeBase           [IoC] dépend de l'abstraction, pas de l'implémentation
              │
              └── CefedemRag(BaseRag)     [S] première stratégie concrète
                    + ask()


┌────────────────────────────────────────────┐
│           KnowledgeBase  (abstraite)       │
│  + index(document)   ← abstraite           │
│  + retrieve(question) ← abstraite          │
│  ◆── VectorDB                         [A]  │
│  ◆── GraphStore                       [A]  │
└──────────────────┬─────────────────────────┘
                   │
        ───────────▷ hérite
        │
        ├── GeneralKnowledgeBase
        │     (corpus institutionnel, géré par l'admin)
        │
        └── PersonalKnowledgeBase
              (par utilisateur, persistée)
              ⚠ lecture seule sur GeneralKnowledgeBase


┌───────────────────────────────────────────┐
│               UserInterface               │
│  + run()                                  │
│  ◆── TranscriptionAgent             [A]  │ ← si entrée audio
│  ◆── VoiceSynthesisProcessor        [A]  │ ← si sortie vocale
│  ----▷ Routes                            │
└───────────────────────────────────────────┘

TranscriptionAgent(Agent)                  [A] peut changer de provider STT
  + transcribe(audio) → texte

VoiceSynthesisProcessor                    [A] peut changer de provider TTS
  + synthesize(texte) → audio

┌──────────────┐
│    Routes    │
│  + endpoints │
│  ----▷ BaseRag    [IoC] ne connaît pas CefedemRag
└──────────────┘


┌──────────────────────────────────┐
│        DocumentIngester          │
│  + ingest(document)              │
│  ◆── DocumentChunker        [S]  │ ← stratégie de chunking interchangeable
│  ◆── VLMProcessor           [A]  │
│  ◆── EntityExtractor        [A]  │
│  ----▷ KnowledgeBase             │ ← écrit dans la KB cible
└──────────────────────────────────┘


┌──────────────────────────────────────┐
│           Ontology              [A]  │
│  (vocabulaire : concepts + relations)│
│  + get_concepts()                    │
│  + get_relations()                   │
└──────────────────────────────────────┘
         ▲
         ----▷ utilisée par EntityExtractor    (guider l'extraction)
         ----▷ utilisée par GraphRetrievalAgent (raisonner sur les relations)
```

---

## Flux

### Flux 1 — Ingestion (remplir les bases)

1. **Réception**
   - DocumentIngester reçoit le fichier
   - Si image → VLMProcessor le convertit en texte

2. **Traitement**
   - DocumentChunker découpe en chunks (avec chevauchement)
   - EntityExtractor extrait entités + relations en suivant le vocabulaire de l'Ontology

3. **Stockage**
   - Chunks + embeddings → VectorDB
   - Entités + relations → GraphStore (structuré selon l'Ontology)

### Flux 2 — Réponse à une question

1. **Réception**
   - UserInterface reçoit la question (texte ou audio)
   - Si audio → TranscriptionAgent convertit en texte
   - AtomicQuestionAgent découpe en questions atomiques

2. **Retrieval**
   - OrchestratorAgent lance VectorRetrievalAgent + GraphRetrievalAgent en parallèle
   - GraphRetrievalAgent utilise l'Ontology pour raisonner (ex : "compositeur" est un type de "musicien" → élargit la traversée)
   - RerankingAgent fusionne et filtre les résultats

3. **Génération**
   - BaseRag construit le prompt avec les chunks retenus
   - Le LLM génère la réponse
   - Si sortie vocale → VoiceSynthesisProcessor convertit en audio
   - UserInterface retourne la réponse (texte ou audio)

---

## Ce qui est repris du projet de référence

- `Agent` : classe de base pour tout module qui appelle un LLM
- `AtomicQuestionAgent` : décomposition des questions complexes
- `RerankingAgent` : filtrage et classement par pertinence
- `VectorDB` : stockage et recherche vectorielle avec ChromaDB
- Modèle d'embedding : `distiluse-base-multilingual-cased-v2` (multilingue, adapté au français)
- Structure des prompts système en fichiers `.txt` séparés

# ODIN

**ODIN** (Optimized Dynamic Intelligent Network) est un assistant IA personnel inspiré de JARVIS. À terme, il doit comprendre les demandes en langage naturel, raisonner, coordonner plusieurs modèles d'IA et exécuter des tâches de manière autonome.

Aujourd'hui, ODIN est un assistant conversationnel multimodal : on peut lui parler, lui écrire ou lui envoyer une image depuis une interface web. Par défaut, on lui parle en touchant une orbe animée et il répond à voix haute ; un mode texte permet aussi de discuter par écrit.

> **Projet en cours de développement** : le fonctionnement d'ODIN évoluera au fil des fonctionnalités. Ce README décrit l'état actuel du projet et sera mis à jour à chaque nouvelle fonctionnalité.

## Fonctionnalités

- **Mode vocal (par défaut)** : l'écran est organisé autour d'une orbe animée sur un fond holographique. L'utilisateur touche l'orbe pour enregistrer sa question, la touche à nouveau pour l'envoyer, puis ODIN répond à voix haute. L'orbe change d'état (accueil, écoute, traitement, réponse) et réagit au volume du micro, puis à la voix d'ODIN. Toucher l'orbe pendant la réponse l'interrompt.
- **Texte de la réponse** : en mode vocal, le texte de la réponse est masqué par défaut. Un bouton « Afficher le texte » (puis « Masquer le texte ») permet de le lire.
- **Mode texte** : un bouton en haut de l'écran bascule vers un chat complet où les questions et les réponses sont uniquement écrites, sans voix. Un bouton « Mode vocal » permet de revenir à l'orbe. Les deux modes partagent la même conversation.
- **Analyse d'images** : l'utilisateur peut joindre une image (JPG, JPEG ou PNG) avec le trombone, en mode vocal comme en mode texte. En mode vocal, l'image est envoyée avec la prochaine question posée à l'oral, et le modèle s'appuie dessus pour répondre.
- **Historique et conversations multiples** : chaque échange (texte et images) est enregistré dans une base SQLite locale, ce qui permet de retrouver ses conversations après un rechargement ou un redémarrage. Un bouton « Conversations » ouvre la liste, groupée par date (Aujourd'hui, Hier, Cette semaine, Plus ancien). On peut ouvrir une ancienne conversation et la poursuivre, la renommer, la supprimer (avec confirmation) ou en démarrer une nouvelle.
- **Contexte du modèle** : à chaque requête, ODIN envoie au modèle le prompt système et les 20 derniers messages de la conversation active. La conversation entière reste consultable, mais le modèle n'en voit qu'une partie.
- **Titres** : le titre d'une conversation reprend les premiers mots de la première question. Une conversation n'est enregistrée qu'à son premier message : au lancement, ODIN démarre sur une conversation vide.
- **Personnalité configurable** : le comportement et le ton de l'assistant sont définis dans `context.txt`, utilisé comme prompt système.

## Technologies

- **Python 3.11**
- **Streamlit** pour l'interface utilisateur, avec un composant personnalisé (HTML, CSS et JavaScript sans dépendance) pour l'orbe, l'enregistrement du micro et la lecture de la réponse
- **Groq** pour l'accès aux modèles :
  - `qwen/qwen3.8-27b` pour la génération des réponses et l'analyse d'images
  - `whisper-large-v3-turbo` pour la transcription audio
- **edge-tts** pour la synthèse vocale (voix `fr-FR-DeniseNeural`)
- **python-dotenv** pour le chargement de la clé API

## Structure du projet

```
.
├── llm_agent.py           # ConversationAgent : appels au modèle, transcription et synthèse vocale
├── conversation_store.py  # ConversationStore : base SQLite, images, contexte envoyé au modèle
├── chat_session.py        # ChatSession : état de navigation (mode, conversation active, historique)
├── history_page.py        # HistoryPage : liste des conversations, ouverture, renommage, suppression
├── user_interface.py      # UserInterface : interface Streamlit (mode vocal, mode texte, styles)
├── voice_orb.py           # VoiceOrb : composant Streamlit de l'orbe, enregistrements et réponses vocales
├── frontend/
│   └── voice_orb/         # Page du composant : orbe animée, micro, lecture de la réponse, bouton de texte
├── static/
│   ├── styles.css         # Styles globaux (fond holographique, mise en page, bulles de chat, liste)
│   └── marble.jpg         # Image du fond
├── .streamlit/
│   └── config.toml        # Thème clair et service des fichiers statiques
├── data/                  # Créé au premier lancement : base odin.db et images (non versionné)
├── context.txt            # Prompt système définissant la personnalité de l'assistant
├── requirements.txt       # Dépendances Python
└── README.md
```

## Installation

1. Cloner le dépôt puis créer et activer un environnement virtuel :

   ```bash
   python3.11 -m venv env
   source env/bin/activate
   ```

2. Installer les dépendances :

   ```bash
   pip install -r requirements.txt
   ```

3. Créer un fichier `.env` à la racine du projet avec sa clé API Groq :

   ```
   GROQ_KEY=ta_cle_groq
   ```

## Lancement

```bash
streamlit run user_interface.py
```

L'interface s'ouvre dans le navigateur, en mode vocal. Au premier enregistrement, le navigateur demande l'autorisation d'utiliser le micro. Il suffit ensuite de toucher l'orbe, de poser sa question, puis de toucher l'orbe à nouveau pour l'envoyer. Les boutons en haut de l'écran donnent accès à la liste des conversations et basculent entre le mode vocal et le mode texte. Les conversations sont enregistrées dans le dossier `data/`, créé automatiquement et ignoré par Git : le supprimer efface tout l'historique.

## Limites actuelles

- L'historique est local à la machine qui lance l'application : il n'est ni synchronisé ni chiffré, et il n'y a pas de comptes utilisateurs.
- Le modèle ne voit que les 20 derniers messages d'une conversation : il peut oublier le début d'une longue discussion.
- Si le modèle est indisponible, la question reste enregistrée dans la conversation mais aucune réponse n'est ajoutée.
- ODIN ne peut que converser : il n'exécute pas encore d'actions.
- La réponse vocale nécessite une connexion internet (service de synthèse vocale de Microsoft Edge) et n'est jouée qu'une seule fois : elle n'est pas conservée dans l'historique.
- L'enregistrement vocal utilise le micro du navigateur : il fonctionne sur `localhost` ou en HTTPS.

## Évolutions prévues

Le fonctionnement décrit ci-dessus changera au fil du développement. Les principales évolutions envisagées sont :

- **Une recherche dans l'historique** : retrouver un échange passé par mot-clé.
- **La gestion de la mémoire** : conserver des informations au-delà d'une session.
- **L'exécution de tâches** : permettre à ODIN d'agir, et non plus seulement de converser.

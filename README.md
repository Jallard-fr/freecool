# Freecool

Free cooling automation for Home Assistant — tells you when to open and close your windows to cool the house naturally, with its own Lovelace card.

Freecool surveille deux capteurs de température (intérieur / extérieur), compare la température intérieure à une température idéale, et détermine automatiquement — le matin et le soir en période estivale — s'il faut **ouvrir** ou **fermer** les fenêtres pour rafraîchir la maison naturellement. Il envoie une notification sur les téléphones choisis au bon moment, et fournit sa propre carte Lovelace pour visualiser l'état en un coup d'œil.

## Fonctionnalités

- 🌡️ Détection intelligente basée sur 2 capteurs de température (intérieur/extérieur) et une température idéale configurable.
- ⏰ Fenêtres matin/soir et mois actifs (saison chaude) configurables.
- 🔍 Configuration assistée : la liste des capteurs de température disponibles est proposée automatiquement, avec pré-sélection si un capteur contient "intérieur"/"extérieur" (ou "indoor"/"outdoor") dans son nom.
- 📱 Notifications push avec icônes, envoyées aux personnes et téléphones choisis lors de la configuration.
- 🪟 Carte Lovelace dédiée, livrée directement dans ce dépôt (aucune ressource externe à ajouter manuellement), avec sélecteur de thème et éditeur visuel.
- 🟢 Icône indiquant si la routine automatique est active *et* actuellement requise, en standby, ou désactivée.

## Installation

### Via HACS (recommandé)

1. Dans HACS, ajoutez ce dépôt (`jallard-fr/freecool`) comme dépôt personnalisé de type **Intégration**.
2. Installez "Freecool" puis redémarrez Home Assistant.
3. La carte Lovelace (`freecool-card.js`) est enregistrée automatiquement au démarrage — aucune ressource à ajouter manuellement.

### Manuellement

1. Copiez le dossier `custom_components/freecool` dans `<config>/custom_components/freecool`.
2. Redémarrez Home Assistant.

## Configuration

1. **Paramètres** → **Appareils et services** → **Ajouter une intégration** → *Freecool*.
2. Choisissez votre capteur de température **intérieure** et **extérieure** (proposés automatiquement si détectés).
3. Définissez la **température idéale** et la **tolérance** avant déclenchement d'une action.
4. Définissez les créneaux **matin** et **soir**, ainsi que les **mois actifs** (saison chaude).
5. Sélectionnez les **personnes** à notifier et les **téléphones** (services `notify.*`) vers lesquels envoyer les alertes.

Ces réglages peuvent être modifiés à tout moment via **Configurer** sur l'intégration.

## Entités créées

| Entité | Description |
| --- | --- |
| `binary_sensor.freecool_etat_ideal_des_fenetres` | `on` = les fenêtres devraient être ouvertes, `off` = fermées. Contient les températures et l'état requis en attributs. |
| `binary_sensor.freecool_routine_active` | `on` quand le mode automatique est activé **et** qu'une action est requise maintenant. |
| `switch.freecool_mode_automatique` | Active/désactive la routine automatique (et donc les notifications). |
| `sensor.freecool_ecart_de_temperature` | Écart intérieur − extérieur, pratique pour un graphique. |

## La carte Lovelace

Ajoutez la carte via l'éditeur de tableau de bord (recherchez "Freecool") ou en YAML :

```yaml
type: custom:freecool-card
title: Freecool
window_state_entity: binary_sensor.freecool_etat_ideal_des_fenetres
routine_active_entity: binary_sensor.freecool_routine_active
auto_switch_entity: switch.freecool_mode_automatique
theme: ""  # nom d'un thème Home Assistant, laissez vide pour le thème par défaut
```

- Le grand icône fenêtre ouverte/fermée reflète l'état idéal calculé.
- Le badge en haut à droite indique si la routine automatique est active (clignote quand une action est requise), en veille, ou désactivée — cliquez dessus pour basculer le mode automatique.
- Le champ `theme` de l'éditeur liste tous les thèmes Home Assistant installés.

## Comment est calculée la recommandation ?

- **Ouvrir** : l'intérieur dépasse la température idéale (+ tolérance) **et** l'extérieur est suffisamment plus frais que l'intérieur.
- **Fermer (action requise)** : l'intérieur est confortable mais l'extérieur est nettement plus chaud (pour garder la fraîcheur à l'intérieur).
- Sinon, aucune action n'est requise et la routine reste en veille.

Les notifications ne sont envoyées qu'une fois par créneau (matin/soir) tant que la recommandation ne change pas, pour éviter le spam.

## Licence

MIT — voir [LICENSE](LICENSE).

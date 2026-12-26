# Vidéos TikTok · Le Patrimoine Simplifié

Fichiers des vidéos publiées sur le compte TikTok « Le Patrimoine Simplifié ».
Ce dépôt est public uniquement pour que TikTok puisse télécharger chaque vidéo au moment de sa publication.
Contenu pédagogique, pas un conseil personnalisé.

## Miniatures

TikTok prend la première image du fichier comme couverture. Avant toute publication, `outils/miniature.py` met donc la miniature de la vidéothèque sur le premier dixième de seconde :
`python3 outils/miniature.py <id> <original.mp4> <miniature.jpg>`

`videos/<id>.mp4` est la version à publier, avec sa miniature. `miniatures.json` garde l'empreinte de l'original et celle de la miniature : tant qu'elles n'ont pas changé, le fichier est à jour. Ne jamais remettre l'original dans `videos/`.

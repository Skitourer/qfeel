# ADR 0002 – Liaison SimConnect maison, SimConnect.dll non fournie

- Statut : acceptée (2026-12)
- Contexte : le paquet Python `SimConnect` est sous AGPL-3.0, qui s'étendrait à qfeel
  (MIT), surtout dans un exécutable empaqueté. qfeel utilise cinq fonctions SimConnect.
  `SimConnect.dll` appartient à Microsoft et sa redistribution par des tiers n'est pas
  clairement autorisée (questions ouvertes sans réponse officielle sur le forum des
  développeurs MSFS).
- Décision : `simconnect.py`, une liaison ctypes vers ces cinq fonctions, avec un
  décodage pur des messages ; la DLL vient du SDK MSFS de l'utilisateur, trouvée via
  les réglages, `MSFS2024_SDK`/`MSFS_SDK`, puis des dossiers connus. Elle est ignorée
  par git et jamais fournie.
- Conséquences : qfeel reste MIT sans dépendance copyleft ; les utilisateurs installent
  une fois le SDK gratuit ; la liaison préfigure ce dont le portage Rust aura besoin.
- Écartées : le paquet AGPL (licence) ; passer qfeel en AGPL (l'utilisateur a choisi
  MIT) ; inclure la DLL (pas d'autorisation écrite de Microsoft).

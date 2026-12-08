// Point d'accès unique à l'API Flask.
// Le cookie de session est HttpOnly : JavaScript ne peut pas le lire,
// le navigateur l'envoie tout seul. Seul le jeton CSRF est gardé ici, en mémoire.

let jetonCsrf = null

export function definirJetonCsrf(jeton) {
  jetonCsrf = jeton
}

export class ErreurApi extends Error {
  constructor(statut, corps) {
    super(corps?.erreur || 'Une erreur est survenue.')
    this.statut = statut
    this.erreurs = corps?.erreurs || {}
  }
}

export async function api(chemin, { methode = 'GET', corps } = {}) {
  const entetes = {}
  if (corps !== undefined) entetes['Content-Type'] = 'application/json'
  if (methode !== 'GET' && jetonCsrf) entetes['X-CSRF-Token'] = jetonCsrf

  const reponse = await fetch(`/api${chemin}`, {
    method: methode,
    headers: entetes,
    body: corps === undefined ? undefined : JSON.stringify(corps),
    credentials: 'same-origin',
  })

  if (reponse.status === 204) return null
  const donnees = await reponse.json().catch(() => null)
  if (!reponse.ok) throw new ErreurApi(reponse.status, donnees)
  return donnees
}

// Éléments partagés : référence, statut, ancienneté et suivi en 3 étapes.

export const LIBELLE_STATUT = {
  ouverte: 'Déposée',
  en_cours: 'En cours',
  resolue: 'Résolue',
}

const ETAPES = ['ouverte', 'en_cours', 'resolue']

export function reference(id) {
  return `REC-${String(id).padStart(4, '0')}`
}

export function dateCourte(iso) {
  return new Date(iso).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' })
}

export function joursDepuis(iso) {
  return Math.floor((Date.now() - new Date(iso).getTime()) / 86_400_000)
}

export function Statut({ statut }) {
  return <span className={`statut statut-${statut}`}>{LIBELLE_STATUT[statut]}</span>
}

// Compteur administratif "J+n" : sa couleur monte avec l'attente
export function Anciennete({ depuis, statut }) {
  const jours = joursDepuis(depuis)
  const niveau = statut === 'resolue' ? 'calme' : jours >= 7 ? 'urgent' : jours >= 3 ? 'attention' : 'calme'
  return (
    <span className={`anciennete anciennete-${niveau}`} title={`Déposée il y a ${jours} jour(s)`}>
      J+{jours}
    </span>
  )
}

// Le suivi façon accusé de réception : Déposée → En cours → Résolue
export function Suivi({ reclamation }) {
  const position = ETAPES.indexOf(reclamation.statut)
  return (
    <ol className="suivi" aria-label="Suivi de la réclamation">
      {ETAPES.map((etape, i) => {
        const etat = i < position ? 'fait' : i === position ? 'actuel' : 'a-venir'
        const date =
          i === 0 ? reclamation.cree_le : i === position && i > 0 ? reclamation.modifiee_le : null
        return (
          <li key={etape} className={`suivi-etape suivi-${etat}`} aria-current={etat === 'actuel' ? 'step' : undefined}>
            <span className="suivi-point" aria-hidden="true" />
            <span className="suivi-libelle">{LIBELLE_STATUT[etape]}</span>
            {date && <span className="suivi-date">{dateCourte(date)}</span>}
          </li>
        )
      })}
    </ol>
  )
}

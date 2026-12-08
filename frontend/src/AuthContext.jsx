import { createContext, useContext, useEffect, useState } from 'react'
import { api, definirJetonCsrf } from './api'

const AuthContext = createContext(null)

export const ACCUEIL_PAR_ROLE = {
  etudiant: '/etudiant',
  agent: '/agent',
  admin: '/admin',
}

export function AuthProvider({ children }) {
  const [utilisateur, setUtilisateur] = useState(null)
  const [chargement, setChargement] = useState(true)

  // Au chargement de la page : la session existe-t-elle déjà ?
  useEffect(() => {
    api('/auth/me')
      .then((d) => {
        definirJetonCsrf(d.csrf)
        setUtilisateur(d.utilisateur)
      })
      .catch(() => setUtilisateur(null))
      .finally(() => setChargement(false))
  }, [])

  async function connexion(email, motDePasse) {
    const d = await api('/auth/login', {
      methode: 'POST',
      corps: { email, mot_de_passe: motDePasse },
    })
    definirJetonCsrf(d.csrf)
    setUtilisateur(d.utilisateur)
    return d.utilisateur
  }

  async function deconnexion() {
    await api('/auth/logout', { methode: 'POST' }).catch(() => {})
    definirJetonCsrf(null)
    setUtilisateur(null)
  }

  return (
    <AuthContext.Provider value={{ utilisateur, chargement, connexion, deconnexion }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}

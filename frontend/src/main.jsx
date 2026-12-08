import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import '@fontsource/atkinson-hyperlegible/400.css'
import '@fontsource/atkinson-hyperlegible/700.css'
import './styles.css'

import { ACCUEIL_PAR_ROLE, AuthProvider, useAuth } from './AuthContext'
import Layout from './components/Layout'
import RouteProtegee from './components/RouteProtegee'
import Login from './pages/Login'
import MesReclamations from './pages/etudiant/MesReclamations'
import NouvelleReclamation from './pages/etudiant/NouvelleReclamation'
import DetailEtudiant from './pages/etudiant/DetailEtudiant'
import FileAgent from './pages/agent/FileAgent'
import TraiterReclamation from './pages/agent/TraiterReclamation'
import Utilisateurs from './pages/admin/Utilisateurs'

// "/" envoie chaque utilisateur vers l'accueil de son rôle
function Accueil() {
  const { utilisateur } = useAuth()
  return <Navigate to={utilisateur ? ACCUEIL_PAR_ROLE[utilisateur.role] : '/login'} replace />
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route element={<Layout />}>
            <Route path="/" element={<Accueil />} />
            <Route element={<RouteProtegee role="etudiant" />}>
              <Route path="/etudiant" element={<MesReclamations />} />
              <Route path="/etudiant/nouvelle" element={<NouvelleReclamation />} />
              <Route path="/etudiant/reclamations/:id" element={<DetailEtudiant />} />
            </Route>
            <Route element={<RouteProtegee role="agent" />}>
              <Route path="/agent" element={<FileAgent />} />
              <Route path="/agent/reclamations/:id" element={<TraiterReclamation />} />
            </Route>
            <Route element={<RouteProtegee role="admin" />}>
              <Route path="/admin" element={<Utilisateurs />} />
            </Route>
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  </StrictMode>,
)

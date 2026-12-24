import { useCallback, useState } from 'react'
import { isSignedIn, signOut } from './api'
import Dashboard from './Dashboard'
import Login from './Login'
import './App.css'

export default function App() {
  const [signedIn, setSignedIn] = useState(isSignedIn)
  const [notice, setNotice] = useState('')

  const handleSignOut = useCallback((message = '') => {
    signOut()
    setNotice(message)
    setSignedIn(false)
  }, [])

  return signedIn ? (
    <Dashboard onSignOut={handleSignOut} />
  ) : (
    <Login notice={notice} onSignedIn={() => setSignedIn(true)} />
  )
}

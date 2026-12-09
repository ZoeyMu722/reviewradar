
import {
  BrowserRouter,
  Routes,
  Route,
} from 'react-router-dom'

import AppLayout from './layouts/AppLayout'
import SearchPage from './pages/SearchPage'

export default function App() {
  return (
    <BrowserRouter>

      <Routes>

        <Route element={<AppLayout />}>

          <Route
            index
            element={<SearchPage />}
          />

        </Route>

      </Routes>

    </BrowserRouter>
  )
}

import { useState } from 'react'

import { Link, Outlet } from 'react-router-dom'
import { Radar, MapPin, Info, ChevronDown } from 'lucide-react'
import ProjectInfo from '../components/ProjectInfo'

export default function AppLayout() {
  const [showProjectInfo, setShowProjectInfo] = useState(false)

  return (
    <div className="min-h-screen flex flex-col">

      <header className="sticky top-0 z-40 border-b
        border-stone-200 bg-white/95 backdrop-blur">

        <div className="max-w-6xl mx-auto px-5 py-4
          flex items-center justify-between gap-4">

          <Link to="/" className="flex items-center gap-3">
            <div className="bg-[#204d43] text-white
              rounded-xl p-2.5">
              <Radar size={25} />
            </div>

            <div>
              <div className="text-xl font-bold
                tracking-tight text-[#204d43]">
                ReviewRadar
              </div>

              <div className="hidden sm:block text-xs
                text-stone-500">
                Evidence-driven dining discovery
              </div>
            </div>
          </Link>

          <div className="flex items-center gap-3">
            <div className="hidden md:flex items-center
              gap-2 text-sm text-stone-500">
              <MapPin size={16} />
              <span>Philadelphia, PA</span>
            </div>

            <button
              type="button"
              aria-expanded={showProjectInfo}
              aria-controls="project-info"
              onClick={() => setShowProjectInfo(value => !value)}
              className="inline-flex items-center gap-2
                rounded-lg border border-stone-200
                px-3 py-2 text-sm font-medium
                text-[#204d43] hover:bg-[#edf2e9]
                transition-colors whitespace-nowrap"
            >
              <Info size={16} />
              About Project
              <ChevronDown
                size={14}
                className={showProjectInfo ? 'rotate-180' : ''}
              />
            </button>
          </div>
        </div>
      </header>

      <main className="flex-1">
        <div hidden={!showProjectInfo}>
          <ProjectInfo />
        </div>
        <Outlet />
      </main>

      <footer className="border-t border-stone-200
        bg-white mt-16">

        <div className="max-w-6xl mx-auto px-5 py-8
          flex flex-col sm:flex-row
          justify-between gap-3 text-sm text-stone-500">

          <div>
            ReviewRadar
          </div>

          <div>
            Real review evidence. Personal preferences.
          </div>
        </div>
      </footer>

    </div>
  )
}

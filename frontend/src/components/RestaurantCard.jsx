
import { useState } from 'react'

import {
  Store,
  ChevronDown,
  ChevronUp,
  Utensils,
  Handshake,
  Armchair,
} from 'lucide-react'

import EvidencePanel from './EvidencePanel'

const aspectConfig = {
  food: {
    label: 'Food',
    icon: Utensils,
  },
  service: {
    label: 'Service',
    icon: Handshake,
  },
  atmosphere: {
    label: 'Atmosphere',
    icon: Armchair,
  },
}


function AspectIndicator({
  aspect,
  properties = [],
}) {

  const config = aspectConfig[aspect]

  if (!config) return null

  const Icon = config.icon

  const hasSupport = properties.some(
    p => (p.support?.length ?? 0) > 0
  )

  const hasContradict = properties.some(
    p => (p.contradict?.length ?? 0) > 0
  )

  let label = 'Insufficient evidence'
  let color = 'text-stone-500 bg-stone-100'

  if (hasSupport && hasContradict) {
    label = 'Mixed evidence'
    color = 'text-amber-700 bg-amber-50'
  } else if (hasSupport) {
    label = 'Supporting evidence'
    color = 'text-emerald-700 bg-emerald-50'
  } else if (hasContradict) {
    label = 'Contradictory evidence'
    color = 'text-red-700 bg-red-50'
  }

  return (
    <div className="flex items-center
      justify-between gap-3 py-2">

      <span className="flex items-center gap-2
        text-sm text-stone-600">
        <Icon size={17} />
        {config.label}
      </span>

      <span className={`rounded-full px-3 py-1
        text-xs font-medium ${color}`}>
        {label}
      </span>

    </div>
  )
}


export default function RestaurantCard({
  restaurant,
  rank,
  cuisine,
}) {

  const [expanded, setExpanded] = useState(false)

  const activeAspects = Object.entries(
    restaurant.aspect_scores ?? {}
  ).filter(([aspect]) =>
    (restaurant.normalized_weights?.[aspect] ?? 0) > 0
  )

  return (
    <article className="rounded-2xl bg-white
      border border-stone-200 shadow-sm p-5
      hover:shadow-md transition-shadow">

      <div className="flex items-start gap-4">

        <div className="w-14 h-14 rounded-xl
          bg-[#e8efe8] text-[#285c49]
          flex items-center justify-center shrink-0">

          <Store size={27} />

        </div>

        <div className="flex-1 min-w-0">

          <div className="text-xs font-semibold
            uppercase tracking-wider text-[#52745e]">

            Recommendation #{rank}

          </div>

          <h3 className="text-xl font-semibold mt-1">
            {restaurant.name}
          </h3>

          <p className="text-sm text-stone-500 mt-1">
            {cuisine ? `${cuisine} · ` : ''}
            Philadelphia, PA
          </p>

        </div>

      </div>

      <div className="border-t border-stone-100
        mt-5 pt-3">

        {activeAspects.map(([aspect]) => (
            <AspectIndicator
            key={aspect}
            aspect={aspect}
            properties={
                restaurant.evidence?.[aspect] ?? []
                }
            />
        ))}

        {!activeAspects.length && (
          <p className="text-sm text-stone-500">
            Ranked by query relevance because no
            weighted preferences were identified.
          </p>
        )}

      </div>

      <button
        type="button"
        aria-expanded={expanded}
        onClick={() => setExpanded(!expanded)}
        className="mt-4 w-full flex items-center
          justify-between gap-2 border
          border-stone-200 rounded-lg px-4 py-3
          text-sm font-medium hover:bg-stone-50"
      >

        Why this restaurant?

        {expanded
          ? <ChevronUp size={18} />
          : <ChevronDown size={18} />
        }

      </button>

      {expanded && (
        <div className="mt-4">

          <EvidencePanel
            evidence={restaurant.evidence}
          />

        </div>
      )}

    </article>
  )
}

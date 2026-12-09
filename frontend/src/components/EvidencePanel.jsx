
import {
  CheckCircle2,
  AlertCircle,
  MinusCircle,
} from 'lucide-react'

const statusConfig = {
  support: {
    label: 'Supporting evidence',
    color: 'text-emerald-700',
    icon: CheckCircle2,
  },
  contradict: {
    label: 'Contradictory evidence',
    color: 'text-red-700',
    icon: AlertCircle,
  },
  mixed: {
    label: 'Mixed evidence',
    color: 'text-amber-700',
    icon: AlertCircle,
  },
  unknown: {
    label: 'Insufficient evidence',
    color: 'text-stone-500',
    icon: MinusCircle,
  },
}

function EvidenceList({ items, type }) {
  if (!items.length) return null

  const positive = type === 'support'

  return (
    <div className="space-y-2 mt-4">

      <h5 className={`text-sm font-medium ${
        positive
          ? 'text-emerald-700'
          : 'text-red-700'
      }`}>
        {positive
          ? 'Supporting reviews'
          : 'Contradictory reviews'}
      </h5>

      {items.map((item, index) => (
        <div
          key={`${item.review_id}-${index}`}
          className={`border-l-2 rounded-r-lg
            p-3 text-sm leading-relaxed ${
              positive
                ? 'bg-emerald-50 border-emerald-500'
                : 'bg-red-50 border-red-400'
            }`}
        >
          <p>“{item.excerpt}”</p>

          <p className="text-xs text-stone-500
            break-all mt-2">
            Review ID: {item.review_id}
          </p>
        </div>
      ))}

    </div>
  )
}

export default function EvidencePanel({
  evidence = {},
}) {

  const entries = Object.entries(evidence)
    .flatMap(([aspect, properties]) =>
      properties.map(property => ({
        ...property,
        aspect,
      }))
    )

  if (!entries.length) {
    return (
      <p className="text-sm text-stone-500">
        No specific preference evidence was identified.
      </p>
    )
  }

  return (
    <div className="space-y-4">

      {entries.map(details => {

        const status =
          statusConfig[details.status] ??
          statusConfig.unknown

        const Icon = status.icon

        const supporting = details.support ?? []
        const contradicting = details.contradict ?? []

        return (
          <section
            key={`${details.aspect}-${details.property}-${details.direction}`}
            className="border border-stone-200
              rounded-xl p-4"
          >

            <div className="text-xs uppercase
              tracking-wide text-stone-500 mb-2">
              {details.aspect}
            </div>

            <div className="flex flex-wrap
              items-center justify-between gap-2">

              <h4 className="font-medium capitalize">
                {details.direction === -1
                  ? 'Avoid: '
                  : ''}
                {details.property}
              </h4>

              <span className={`flex items-center
                gap-1 text-xs ${status.color}`}>
                <Icon size={15} />
                {status.label}
              </span>

            </div>

            <div className="flex flex-wrap gap-3
              mt-3 text-xs">

              <span className="text-emerald-700">
                {supporting.length} supporting
              </span>

              <span className="text-red-700">
                {contradicting.length} contradictory
              </span>

              <span className="text-stone-500">
                {details.unknown_reviews ?? 0} unknown
              </span>

            </div>

            <EvidenceList
              items={supporting}
              type="support"
            />

            <EvidenceList
              items={contradicting}
              type="contradict"
            />

            {details.status === 'unknown' && (
              <p className="mt-3 text-sm text-stone-500">
                The retrieved reviews do not provide
                clear evidence for this preference.
              </p>
            )}

            <p className="mt-4 text-xs text-stone-400">
              Evidence is selected from retrieved
              reviews, not all restaurant reviews.
            </p>

          </section>
        )
      })}

    </div>
  )
}

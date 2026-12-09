
import {
  Sparkles,
  CheckCircle2,
  XCircle,
  HelpCircle,
  AlertCircle,
} from 'lucide-react'

const STATUS = {
  support: {
    label: 'Supported',
    icon: CheckCircle2,
    color: 'text-emerald-700',
  },
  contradict: {
    label: 'Contradicted',
    icon: XCircle,
    color: 'text-red-700',
  },
  mixed: {
    label: 'Mixed evidence',
    icon: AlertCircle,
    color: 'text-amber-700',
  },
  unknown: {
    label: 'Insufficient evidence',
    icon: HelpCircle,
    color: 'text-stone-500',
  },
}

function PreferenceStatus({ preference }) {
  const config =
    STATUS[preference.status] ?? STATUS.unknown

  const Icon = config.icon

  return (
    <div className="flex items-start gap-2 text-sm">
      <Icon
        size={16}
        className={`mt-0.5 shrink-0 ${config.color}`}
      />

      <div>
        <p className="font-medium capitalize">
          {preference.direction === -1
            ? 'Avoid: '
            : ''}
          {preference.property}
        </p>

        <p className={`text-xs ${config.color}`}>
          {config.label}
        </p>
      </div>
    </div>
  )
}

function ReviewSource({ source }) {
  return (
    <div className="rounded-lg bg-stone-50
      border border-stone-200 p-3">

      <p className="text-xs font-medium
        text-stone-500 mb-1">
        {source.id} · Original review
      </p>

      <p className="text-sm text-stone-700">
        “{source.excerpt}”
      </p>



    </div>
  )
}

export default function ComparisonPanel({
  comparison,
}) {
  if (!comparison) return null

  const modeLabels = {
    llm: 'AI-generated observations',
    partial_llm: 'Partial AI explanation',
    evidence_only: 'Evidence-only comparison',
  }

  return (
    <section className="rounded-2xl border
      border-[#cddbcf] bg-white p-5 md:p-6
      space-y-5">

      <div className="flex items-center gap-2">
        <Sparkles
          size={22}
          className="text-[#285c49]"
        />

        <h2 className="text-xl font-bold
          text-[#204d43]">
          Restaurant Comparison
        </h2>
      </div>

      <div className="flex flex-wrap gap-2
        text-xs text-stone-500">

        <span>
          {modeLabels[comparison.mode]}
        </span>

        <span>·</span>



      </div>

      {comparison.mode !== 'llm' && (
        <div className="rounded-lg bg-stone-100
          p-3 text-sm text-stone-600">
          AI explanations are incomplete or unavailable.
          Original review evidence is shown below.
        </div>
      )}

      <div className="grid grid-cols-1
        md:grid-cols-2 gap-4">

        {comparison.restaurants.map(restaurant => {

          const claims = comparison.claims.filter(
            claim =>
              claim.restaurant_id === restaurant.id
          )

          const sources = comparison.sources.filter(
            source =>
              source.restaurant_id === restaurant.id
          )

          return (
            <article
              key={restaurant.id}
              className="rounded-xl border
                border-stone-200 p-4 space-y-4"
            >

              <div>
                <p className="text-xs
                  text-stone-500">
                  Rank #{restaurant.rank}
                </p>

                <h3 className="text-lg
                  font-semibold mt-1">
                  {restaurant.name}
                </h3>

                {comparison.recommended ===
                  restaurant.id && (
                  <p className="text-xs
                    text-[#285c49] mt-1">
                    Higher-ranked match
                  </p>
                )}


              </div>

              <div className="border-t
                border-stone-100 pt-3 space-y-3">

                {restaurant.preferences.map(
                  (preference, index) => (
                    <PreferenceStatus
                      key={index}
                      preference={preference}
                    />
                  )
                )}

                {restaurant.preferences.length === 0 && (
                  <p className="text-sm text-stone-500">
                    No explicit preferences detected.
                  </p>
                )}

              </div>

              {claims.length > 0 && (
                <div className="border-t
                  border-stone-100 pt-3 space-y-2">

                  <h4 className="text-sm font-semibold">
                    AI Summary
                  </h4>

                  {claims.map(claim => (
                    <p
                      key={claim.evidence_id}
                      className="text-sm text-stone-700"
                    >
                      {claim.claim}
                      {' '}
                      <span className="font-medium
                        text-[#285c49]">
                        [{claim.evidence_id}]
                      </span>
                    </p>
                  ))}

                </div>
              )}


<details className="rounded-lg border
  border-stone-200">

  <summary className="cursor-pointer
    px-3 py-3 text-sm font-medium
    text-[#285c49] hover:bg-stone-50">

    View review evidence ({sources.length})

  </summary>

  <div className="px-3 pb-3 space-y-2">

    {sources.map(source => (
      <ReviewSource
        key={source.id}
        source={source}
      />
    ))}

    {sources.length === 0 && (
      <p className="text-sm text-stone-500">
        No matching review evidence.
      </p>
    )}

  </div>

</details>


            </article>
          )
        })}

      </div>



      <p className="text-xs text-stone-500
      leading-relaxed">
      AI summaries are based on historical reviews
      and may contain errors. Missing evidence
      does not confirm restaurant conditions.
      </p>

    </section>
  )
}

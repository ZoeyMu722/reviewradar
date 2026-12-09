
import {
  Utensils,
  Handshake,
  Armchair,
} from 'lucide-react'

const aspects = [
  {
    key: 'food',
    label: 'Food',
    description: 'Taste and food quality',
    icon: Utensils,
  },
  {
    key: 'service',
    label: 'Service',
    description: 'Staff and service experience',
    icon: Handshake,
  },
  {
    key: 'atmosphere',
    label: 'Atmosphere',
    description: 'Ambience and comfort',
    icon: Armchair,
  },
]

export default function PreferenceSliders({
  weights,
  onChange,
}) {

  function updateWeight(key, value) {
    onChange({
      ...weights,
      [key]: Number(value),
    })
  }

  return (
    <div className="rounded-2xl border border-stone-200
      bg-white p-5">

      <div className="mb-5">
        <h3 className="font-semibold text-lg">
          What matters most to you?
        </h3>

        <p className="text-sm text-stone-500 mt-1">
          Set the importance of each preference.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3
        gap-6">

        {aspects.map((aspect) => {
          const Icon = aspect.icon

          return (
            <div key={aspect.key}>

              <div className="flex items-center
                justify-between gap-2 mb-2">

                <label
                  htmlFor={`weight-${aspect.key}`}
                  className="flex items-center gap-2
                    font-medium"
                >
                  <Icon size={18} />
                  {aspect.label}
                </label>

                <span className="text-[#285c49]
                  font-semibold tabular-nums">

                  {weights[aspect.key]}/5

                </span>
              </div>

              <p className="text-xs text-stone-500 mb-3">
                {aspect.description}
              </p>

              <input
                id={`weight-${aspect.key}`}
                type="range"
                min="0"
                max="5"
                step="1"
                value={weights[aspect.key]}
                onChange={(event) =>
                  updateWeight(
                    aspect.key,
                    event.target.value
                  )
                }
                className="w-full"
              />

              <div className="flex justify-between
                text-xs text-stone-400 mt-1">
                <span>Not important</span>
                <span>Essential</span>
              </div>

            </div>
          )
        })}

      </div>

      <p className="text-xs text-stone-500 mt-5">
        Weights apply to preferences identified in
        your search query.
      </p>

    </div>
  )
}

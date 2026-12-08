
import { Search, LoaderCircle } from 'lucide-react'
import PreferenceSliders from './PreferenceSliders'

const examples = [
  'Quiet Italian restaurant with excellent food',
  'Chinese restaurant with delicious food',
  'Great food and friendly staff',
]

export default function SearchForm({
  query,
  setQuery,
  cuisine,
  setCuisine,
  cuisines,
  weights,
  setWeights,
  loading,
  onSearch,
}) {

  function handleSubmit(event) {
    event.preventDefault()

    if (!query.trim() || loading) return

    onSearch()
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="space-y-5"
    >

      <div className="bg-white rounded-2xl border
        border-stone-200 shadow-sm p-4">

        <label
          htmlFor="search-query"
          className="block text-sm font-medium mb-2"
        >
          What are you looking for?
        </label>

        <div className="flex items-start gap-3">

          <Search
            size={23}
            className="mt-3 text-stone-400 shrink-0"
          />

          <textarea
            id="search-query"
            rows={2}
            value={query}
            onChange={(event) =>
              setQuery(event.target.value)
            }
            placeholder="A quiet restaurant with great food..."
            maxLength={500}
            className="w-full resize-none py-3
              text-lg outline-none"
            required
          />

        </div>

        <div className="border-t border-stone-100
          pt-4 flex flex-wrap gap-2">

          {examples.map((example) => (
            <button
              type="button"
              key={example}
              onClick={() => setQuery(example)}
              className="rounded-full bg-stone-100
                hover:bg-stone-200 px-3 py-2
                text-xs text-stone-600"
            >
              {example}
            </button>
          ))}

        </div>
      </div>

      <div className="flex flex-wrap items-center
        gap-3">

        <label
          htmlFor="cuisine"
          className="text-sm font-medium"
        >
          Cuisine
        </label>

        <select
          id="cuisine"
          value={cuisine}
          onChange={(event) =>
            setCuisine(event.target.value)
          }
          className="bg-white border border-stone-200
            rounded-lg px-4 py-2.5 text-sm"
        >
          <option value="Auto">Auto detect</option>
          <option value="Any cuisine">Any cuisine</option>

          {cuisines.map((item) => (
            <option key={item} value={item}>
              {item}
            </option>
          ))}
        </select>

        <span className="text-xs text-stone-500">
          Optional cuisine filter
        </span>

      </div>

      <PreferenceSliders
        weights={weights}
        onChange={setWeights}
      />

      <button
        type="submit"
        disabled={loading || !query.trim()}
        className="w-full rounded-xl bg-[#204d43]
          hover:bg-[#173c33] text-white py-4
          font-semibold flex items-center
          justify-center gap-2 transition-colors"
      >

        {loading ? (
          <>
            <LoaderCircle
              size={20}
              className="animate-spin"
            />
            Finding restaurants...
          </>
        ) : (
          <>
            <Search size={20} />
            Find Restaurants
          </>
        )}

      </button>

    </form>
  )
}

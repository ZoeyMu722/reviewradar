
import { useEffect, useState } from 'react'

import {
  MapPin,
  Search,
  AlertCircle,
  Database,
  Sparkles,
  LoaderCircle,
} from 'lucide-react'

import SearchForm from '../components/SearchForm'
import RestaurantCard from '../components/RestaurantCard'
import ComparisonPanel from '../components/ComparisonPanel'

import {
  getMetadata,
  searchRestaurants,
  compareRestaurants,
} from '../services/api'


const DEFAULT_WEIGHTS = {
  food: 5,
  service: 3,
  atmosphere: 3,
}

export default function SearchPage() {

  const [query, setQuery] = useState('')

  const [cuisine, setCuisine] = useState('Auto')

  const [weights, setWeights] = useState(
    DEFAULT_WEIGHTS
  )

  const [metadata, setMetadata] = useState(null)

  const [metadataError, setMetadataError] =
    useState('')

  const [result, setResult] = useState(null)

  const [loading, setLoading] = useState(false)

  const [error, setError] = useState('')
  const [comparison, setComparison] = useState(null)

  const [comparing, setComparing] = useState(false)

  const [compareError, setCompareError] = useState('')


  useEffect(() => {

    let cancelled = false

    async function loadMetadata() {

      try {

        const data = await getMetadata()

        if (!cancelled) {
          setMetadata(data)
        }

      } catch {

        if (!cancelled) {
          setMetadataError(
            'Unable to load dataset information.'
          )
        }

      }
    }

    loadMetadata()

    return () => {
      cancelled = true
    }

  }, [])


  async function handleSearch() {

    if (!query.trim() || loading || comparing) return

    setLoading(true)
    setError('')
    setResult(null)
    setComparison(null)
    setCompareError('')

    try {

      const data = await searchRestaurants({

        query: query.trim(),

        cuisine:
          cuisine === 'Auto'
            ? null
            : cuisine,

        weights: { ...weights },

      })

      setResult(data)

    } catch (err) {

      const detail = err.response?.data?.detail

      setError(
        typeof detail === 'string'
          ? detail
          : 'Search failed. Please check the API server.'
      )

    } finally {

      setLoading(false)

    }
  }

  async function handleCompare() {
  if (!result || comparing || loading) return

  if ((result.weighted ?? []).length < 2) return

  setComparing(true)
  setCompareError('')
  setComparison(null)

  try {
    const data = await compareRestaurants({
      query: result.query,

      cuisine: result.cuisine ?? 'Any cuisine',

      retrieval: result.retrieval ?? 'bm25',

      weights: result.weights,
    })

    setComparison(data)

  } catch (err) {
    const detail = err.response?.data?.detail

    setCompareError(
      typeof detail === 'string'
        ? detail
        : 'Unable to generate comparison. Please try again.'
    )

  } finally {
    setComparing(false)
  }
}

  const restaurants = result?.weighted ?? []

  const detectedAspects = new Set(
    (result?.preferences ?? []).map(
      preference => preference.aspect
    )
  )

  const unusedWeights = result
    ? Object.entries(result.weights ?? {})
        .filter(([aspect, weight]) =>
          weight > 0 && !detectedAspects.has(aspect)
        )
        .map(([aspect]) => aspect)
    : []


  return (
    <div>

      <section className="bg-[#edf2e9]
        border-b border-stone-200">

        <div className="max-w-4xl mx-auto
          px-5 pt-12 pb-10">

          <div className="text-center mb-8">

            <div className="inline-flex items-center
              gap-2 text-xs font-semibold
              tracking-widest uppercase
              text-[#52745e] mb-4">

              <MapPin size={15} />
              Philadelphia dining

            </div>

            <h1 className="text-4xl md:text-5xl
              font-bold tracking-tight
              text-[#204d43] leading-tight">

              Find your kind of restaurant.

            </h1>

            <p className="text-stone-600 mt-4
              text-base md:text-lg">

              Real reviews. Personal preferences.
              Better decisions.

            </p>

          </div>

          <SearchForm
            query={query}
            setQuery={setQuery}
            cuisine={cuisine}
            setCuisine={setCuisine}
            cuisines={metadata?.cuisines ?? []}
            weights={weights}
            setWeights={setWeights}
            loading={loading || comparing}
            onSearch={handleSearch}
          />

          {metadata && (
            <div className="flex flex-wrap
              justify-center items-center gap-2
              text-xs text-stone-500 mt-5">

              <Database size={14} />

              {metadata.review_count.toLocaleString()}
              {' '}reviews

              <span>·</span>

              {metadata.restaurant_count}
              {' '}restaurants

            </div>
          )}

          {metadataError && (
            <p className="text-center text-xs
              text-stone-500 mt-4">
              {metadataError}
            </p>
          )}

        </div>
      </section>


      <section
        className="max-w-4xl mx-auto px-5 py-10"
        aria-live="polite"
      >

        {error && (
          <div className="rounded-xl border
            border-red-200 bg-red-50
            text-red-700 p-4 flex items-center gap-3">

            <AlertCircle size={20} />
            {error}

          </div>
        )}


        {loading && (
          <div className="space-y-4">

            <p className="text-stone-500">
              Retrieving and analyzing review evidence...
            </p>

            {[1, 2, 3].map((item) => (
              <div
                key={item}
                className="bg-white rounded-2xl
                  border border-stone-200 p-6
                  animate-pulse space-y-4"
              >
                <div className="h-5 w-1/2
                  rounded bg-stone-200" />

                <div className="h-4 w-3/4
                  rounded bg-stone-100" />

                <div className="h-4 w-1/3
                  rounded bg-stone-100" />
              </div>
            ))}

          </div>
        )}


        {!result && !loading && !error && (
          <div className="text-center py-10
            text-stone-500">

            <Search
              size={35}
              className="mx-auto mb-4 text-stone-300"
            />

            <h2 className="font-medium text-lg">
              Discover restaurants based on what you value.
            </h2>

            <p className="text-sm mt-2">
              Enter a search query to get started.
            </p>

          </div>
        )}


        {result && !loading && (
          <div className="space-y-5">

            <div className="flex flex-wrap
              items-center justify-between gap-3">

              <h2 className="text-2xl font-bold">
                Recommended for you
              </h2>

              <span className="text-sm text-stone-500">
                {restaurants.length} of
                {' '}{result.candidates} candidates
              </span>

            </div>

            <p className="text-sm text-stone-600">
              Results for “{result.query}”
            </p>


            <div className="flex flex-wrap gap-2">

              {result.cuisine && (
                <span className="rounded-full
                  bg-[#e4ede3] px-3 py-1
                  text-sm text-[#285c49]">

                  {result.cuisine}

                </span>
              )}

              {(result.preferences ?? []).map(
                (preference, index) => (

                  <span
                    key={`${preference.property}-${index}`}
                    className="rounded-full
                      bg-white border border-stone-200
                      px-3 py-1 text-sm"
                  >

                    {preference.direction === -1
                      ? 'Avoid: '
                      : ''}

                    {preference.property}

                  </span>
                )
              )}

            </div>


            {unusedWeights.length > 0 && (
              <div className="text-sm
                text-stone-600 bg-stone-100
                rounded-lg p-3">

                No explicit preference was detected for
                {' '}{unusedWeights.join(', ')}.
                These weights were not used in ranking.

              </div>
            )}


            {restaurants.length === 0 && (
              <div className="rounded-xl bg-white
                border border-stone-200 p-8 text-center">

                <h3 className="font-medium">
                  No matching restaurants found.
                </h3>

                <p className="text-sm
                  text-stone-500 mt-2">

                  Try a different cuisine or search query.

                </p>

              </div>
            )}


            {restaurants.length >= 2 && (
              <div className="flex flex-wrap
                items-center justify-between gap-3">

                <p className="text-sm text-stone-500">
                  Compare the top two matches using review evidence.
                </p>

                <button
                  type="button"
                  onClick={handleCompare}
                  disabled={comparing || loading}
                  className="inline-flex items-center gap-2
                    rounded-xl bg-[#285c49] px-4 py-3
                    text-sm font-medium text-white
                    hover:bg-[#204d43]
                    disabled:opacity-50
                    disabled:cursor-not-allowed
                    transition-colors"
                >

                  {comparing ? (
                    <LoaderCircle
                      size={17}
                      className="animate-spin"
                    />
                  ) : (
                    <Sparkles size={17} />
                  )}

                  {comparing
                    ? 'Generating comparison...'
                    : 'AI Compare Top 2'}

                </button>

              </div>
            )}

            {comparing && (
              <div className="rounded-xl border
                border-stone-200 bg-white p-5">

                <p className="text-sm font-medium
                  text-[#285c49]">
                  Analyzing review evidence with Qwen...
                </p>

                <p className="text-xs text-stone-500 mt-2">
                  This may take a minute, especially on the first request.
                </p>

                <div className="animate-pulse space-y-3 mt-4">
                  <div className="h-4 w-3/4
                    rounded bg-stone-200" />
                  <div className="h-4 w-1/2
                    rounded bg-stone-200" />
                  <div className="h-4 w-2/3
                    rounded bg-stone-200" />
                </div>

              </div>
            )}

            {compareError && (
              <div className="rounded-xl border
                border-red-200 bg-red-50 p-4
                text-sm text-red-700">
                {compareError}
              </div>
            )}

            {comparison && (
              <ComparisonPanel comparison={comparison} />
            )}


            {restaurants.map((restaurant, index) => (
              <RestaurantCard
                key={restaurant.business_id}
                restaurant={restaurant}
                rank={index + 1}
                cuisine={result.cuisine}
              />
            ))}


            {restaurants.length > 0 && (
              <p className="text-xs text-stone-500
                leading-relaxed">

                Recommendations are based on available
                review evidence in the research dataset.
                Restaurant availability and current
                operating status are not verified.

              </p>
            )}

          </div>
        )}

      </section>

    </div>
  )
}

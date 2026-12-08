
import { useEffect, useState } from 'react'

import {
  MapPin,
  Search,
  AlertCircle,
  Database,
} from 'lucide-react'

import SearchForm from '../components/SearchForm'
import RestaurantCard from '../components/RestaurantCard'

import {
  getMetadata,
  searchRestaurants,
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

    if (!query.trim() || loading) return

    setLoading(true)
    setError('')
    setResult(null)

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
            loading={loading}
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

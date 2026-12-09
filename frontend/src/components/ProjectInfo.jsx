import { Code, Database, ExternalLink, FileText } from 'lucide-react'

const stats = [
  { value: '9,130', label: 'Reviews' },
  { value: '466', label: 'Restaurants' },
  { value: '4', label: 'Retrieval methods' },
]

const findings = [
  { method: 'BM25', count: 3 },
  { method: 'TF-IDF', count: 4 },
  { method: 'Semantic', count: 6 },
]

export default function ProjectInfo() {
  return (
    <section
      id="project-info"
      className="bg-[#edf2e9] border-b border-stone-200"
      aria-labelledby="project-info-title"
    >
      <div className="max-w-6xl mx-auto px-5 py-8">
        <div className="bg-white rounded-2xl border
          border-stone-200 p-6 md:p-8 space-y-8">

          <div>
            <p className="text-xs font-semibold uppercase
              tracking-widest text-[#52745e] mb-2">
              WPI · CS547 Information Retrieval · Fall 2026
            </p>

            <h2 id="project-info-title"
              className="text-3xl font-bold text-[#204d43]">
              About ReviewRadar
            </h2>

            <p className="text-stone-600 mt-3 leading-relaxed">
              An evidence-driven restaurant search system
              that combines information retrieval,
              personalized preferences, and review-grounded
              AI comparisons.
            </p>
          </div>

          <div className="grid grid-cols-3 gap-3">
            {stats.map(({ value, label }) => (
              <div key={label}
                className="rounded-xl bg-[#edf2e9]
                  p-4 text-center">
                <div className="text-2xl md:text-3xl
                  font-bold text-[#204d43]">
                  {value}
                </div>
                <div className="text-xs text-stone-600 mt-1">
                  {label}
                </div>
              </div>
            ))}
          </div>

          <div>
            <h3 className="text-lg font-bold text-[#204d43]">
              Research Questions
            </h3>

            <ul className="list-disc pl-5 mt-3 space-y-2
              text-sm text-stone-600 leading-relaxed">
              <li>
                How do lexical and semantic retrieval
                methods differ in restaurant search?
              </li>
              <li>
                How can individual preferences influence
                restaurant ranking?
              </li>
              <li>
                How can review evidence support transparent
                AI-generated restaurant comparisons?
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-lg font-bold text-[#204d43]">
              Our Approach
            </h3>

            <div className="grid sm:grid-cols-2 gap-3 mt-3">
              {[
                [
                  '01 · Retrieval',
                  'BM25, TF-IDF, MiniLM semantic retrieval, and hybrid reciprocal rank fusion.'
                ],
                [
                  '02 · Personalized Ranking',
                  'Cuisine filtering and preference-aware scoring across food, service, and atmosphere.'
                ],
                [
                  '03 · Review Evidence',
                  'Context-aware rules identify supporting, contradictory, mixed, and unknown evidence.'
                ],
                [
                  '04 · AI Comparison',
                  'Qwen generates comparisons grounded in selected review excerpts, with evidence-based fallback.'
                ],
              ].map(([title, description]) => (
                <div key={title}
                  className="border border-stone-200
                    rounded-xl p-4">
                  <h4 className="font-semibold
                    text-[#285c49] text-sm">
                    {title}
                  </h4>
                  <p className="text-sm text-stone-600
                    mt-2 leading-relaxed">
                    {description}
                  </p>
                </div>
              ))}
            </div>
          </div>

          <div>
            <h3 className="text-lg font-bold text-[#204d43]">
              Evaluation & Key Findings
            </h3>

            <p className="text-sm text-stone-600 mt-2">
              Number of development queries in which
              preference-aware ranking changed the
              top-ranked restaurant.
            </p>

            <div className="space-y-4 mt-5">
              {findings.map(({ method, count }) => (
                <div key={method}
                  className="flex items-center gap-3">
                  <span className="w-20 text-sm
                    text-stone-600">
                    {method}
                  </span>

                  <div className="flex-1 h-4
                    bg-stone-100 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-[#52745e]
                        rounded-full"
                      style={{ width: `${count / 6 * 100}%` }}
                    />
                  </div>

                  <span className="text-sm font-semibold
                    text-[#204d43]">
                    {count}/6
                  </span>
                </div>
              ))}
            </div>

            <p className="text-sm text-stone-600 mt-5
              leading-relaxed">
              Personalized ranking changes restaurant
              ordering and exposes evidence behind
              recommendations. These exploratory results
              demonstrate ranking sensitivity, not
              independently verified improvements in
              retrieval accuracy.
            </p>
          </div>

          <div>
            <h3 className="text-lg font-bold text-[#204d43]">
              Limitations
            </h3>

            <p className="text-sm text-stone-600 mt-2
              leading-relaxed">
              The dataset contains historical reviews.
              Restaurant operating status is not verified.
              Evidence classification is rule-based, and
              the exploratory evaluation does not include
              independent human relevance judgments.
              Generated comparisons may still contain errors.
            </p>
          </div>

          <div className="border-t border-stone-200 pt-6">
            <h3 className="text-lg font-bold text-[#204d43]">
              Project Resources
            </h3>

            <div className="flex flex-wrap gap-3 mt-4">
              {[
                {
                  label: 'Source Code & README',
                  url: 'https://github.com/taloos113/reviewradar',
                  Icon: Code,
                },
                {
                  label: 'Original Yelp Dataset',
                  url: 'https://www.yelp.com/dataset',
                  Icon: Database,
                },
                {
                  label: 'Philadelphia Review Archive',
                  url: 'https://www.kaggle.com/datasets/reisdrj/finaldata',
                  Icon: Database,
                },
                {
                  label: 'Dataset & Preprocessing',
                  url: 'https://github.com/taloos113/reviewradar/blob/main/docs/DATASET.md',
                  Icon: FileText,
                },
              ].map(({ label, url, Icon }) => (
                <a key={label}
                  href={url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2
                    border border-stone-200 rounded-lg
                    px-3 py-2 text-sm text-[#285c49]
                    hover:bg-[#edf2e9] transition-colors">
                  <Icon size={16} />
                  {label}
                  <ExternalLink size={13} />
                </a>
              ))}
            </div>

            <p className="text-xs text-stone-500 mt-3">
              Dataset preparation and environment setup
              instructions are available in the repository.
              Access to the exact project subset is subject
              to applicable data permissions.
            </p>
          </div>

          <div className="border-t border-stone-200 pt-5">
            <h3 className="font-semibold text-[#204d43]">
              Project Team
            </h3>

            <p className="text-sm text-stone-600 mt-2">
              Ping Li · Zongyu Mu · Yongli Bao
            </p>
          </div>

        </div>
      </div>
    </section>
  )
}

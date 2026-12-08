# ReviewRadar: Evidence-Aware Restaurant Search

CS 547 / DS 547 Information Retrieval  
Zongyu Mu, Ping Li, and Yongli Bao

## Abstract

ReviewRadar searches historical Yelp reviews for Philadelphia restaurants and ranks results according to preferences for food, service, and atmosphere. A Gradio interface displays supporting and contradicting excerpts with review IDs and offers a cited Qwen comparison. This report documents the deployed system, the evaluation protocol, and the verified operational results. It also reports exploratory automated evaluation results for the BGE ranking pilot and the MiniLM-based Qwen claim assessment.

## 1. Data

We joined the review and business CSVs in the [Philadelphia archive](https://www.kaggle.com/datasets/reisdrj/finaldata) on `business_id` and filtered the business table to Philadelphia, PA, with the Restaurants category. From businesses with at least 20 reviews in the source metadata, we selected 466 using seeded hash ordering and sampled 19 or 20 reviews per business using seeded reservoir sampling. The resulting corpus contains 9,130 reviews. Each record preserves its original review ID, restaurant ID, text, star rating, and date. The dataset manifest records the input archive hash, output CSV hash, sampling seed, and category counts. This evaluation uses the rebuilt subset.

## 2. Retrieval and ranking

A rules-based parser identifies a cuisine and preferences such as quiet atmosphere, fast service, and fresh food. MiniLM encodes queries and reviews as normalized 384-dimensional vectors. FAISS uses inner product to retrieve by cosine similarity. After cuisine filtering, both rankers use the same candidate restaurants and up to eight retrieved reviews per restaurant.

The semantic baseline ranks restaurants by the mean similarity of their three highest-scoring reviews. The weighted method examines the same retrieved reviews and labels statements for each requested property as supporting, contradicting, or unknown. It keeps up to three supporting and three contradicting reviews per property. If the corresponding counts are S and C, the property score is (S − C) / (S + C + 2). Property scores are averaged within each requested aspect and combined using normalized user weights. Semantic similarity breaks ties.

The interface exposes cuisine filtering, three aspect weights, the top five results, review IDs, and a comparison of the top two restaurants. Qwen2.5-0.5B-Instruct generates a comparison from selected excerpts. The application checks evidence keys and rejects lines that fail its output checks.

## 3. Evaluation protocol

The query set contains eight development queries and 24 test queries. For each test query, the top five results from each ranker are pooled, deduplicated, and shuffled with rank and method identity hidden. The resulting 188 query–restaurant pairs use a 0–2 relevance scale and a separate insufficient-evidence flag. The MiniLM candidate pool is included for reproducibility. The scored pilot used a separate pool and computed pooled nDCG@5 and paired query-level bootstrap intervals.

The evidence set contains 88 excerpts sampled across predicted categories. The evidence label vocabulary is support, contradict, or unknown. The published Macro-F1 is from the BGE pilot sample. Each of the 42 returned Qwen claims was assessed against its cited excerpt.

## 4. System verification

The system ran offline on Windows 11 with Python 3.12.10, FAISS 1.16.0, and Gradio 6.32.0. MiniLM produced normalized vectors for all 9,130 reviews. Gradio search, comparison, and cited explanation endpoints passed a live localhost test.

For “quiet Italian restaurant with excellent food,” DaMò Pasta Lab and Mari BYO ranked in the top three under both weight settings. With greater atmosphere weight, the top five were La Fuente Pizzateria, DaMò Pasta Lab, Mari BYO, Monsú, and Nook Bakery & Coffee Bar. With greater food weight, they were DaMò Pasta Lab, Mari BYO, Eatalia, Roberto Cafe, and Italian Express. All 36 checked evidence excerpts matched their review text and restaurant IDs.

The rankings above use the current negation rules, which also treat words such as “hardly,” “barely,” and “nothing” as negation and accept phrases such as “not that loud.” Before this change, La Fuente Pizzateria also ranked first under greater food weight, Italian Express did not appear, and 38 excerpts were checked. The measurements in the table below and the results in Section 5 were produced before this change.

| Operational measure | Result |
| --- | ---: |
| Test queries with different top-five order | 22 / 24 |
| Test queries with different top-five membership | 20 / 24 |
| Warm retrieval latency, median / P95 | 25.7 / 29.5 ms |
| Warm ranking latency, median / P95 | 28.3 / 70.0 ms |
| Queries that returned a cited Qwen explanation | 23 / 24 |
| Returned claims with traceable review ID and excerpt | 42 / 42 |
| Discarded generation lines | 17 |
| Warm generation latency, median | 6.09 s |

One test query had no matching evidence for the top two restaurants. The latency measurements exclude the first timed query for each component. Citation provenance is verified against the corpus, and semantic support is evaluated independently.

## 5. Automated evaluation

A single set of automated labels covers the BGE + NumPy pilot's 183 restaurant candidates and 77 evidence excerpts. The ranking labels were assigned without viewing method or rank positions. The Qwen assessment uses 42 claims from the MiniLM + FAISS run and checks each complete claim against its displayed excerpt.

| Configuration | Measure | Result |
| --- | --- | ---: |
| BGE + NumPy | Baseline nDCG@5 | 0.723 |
| BGE + NumPy | Evidence-weighted nDCG@5 | 0.887 |
| BGE + NumPy | Paired difference (95% query bootstrap interval) | +0.164 (+0.097 to +0.232) |
| BGE + NumPy | Evidence-weighted wins / ties / losses | 18 / 3 / 3 |
| BGE + NumPy | Evidence Macro-F1 | 0.875 |
| MiniLM + FAISS + Qwen | Fully supported claims | 30 / 42 (71.4%) |

These are exploratory results under a single set of labels. Inter-reviewer agreement and MiniLM + FAISS ranking nDCG@5 and evidence Macro-F1 were not measured. The bootstrap interval estimates variation across queries under the fixed pilot labels.

## 6. Limitations

The ranking comparison depends on the pooled candidates and the evidence available among the retrieved reviews. The eight-review cap may omit useful opinions. The excerpt sample is stratified by predicted class, so its class mix differs from the full collection. Historical reviews may describe conditions that have changed. The sampling frame does not exclude closed businesses: 183 of the 466 sampled restaurants (39%) are marked closed in the source metadata, so results can include restaurants that no longer operate. The Restaurants category is also broad and includes businesses such as bars and coffee shops that Yelp lists under it. An excerpt can be correctly attributed to a restaurant and still provide insufficient support for a generated claim.

## Reproduction

See [README.md](README.md) for setup, the local demonstration, and scoring commands.

"""Launch the proposal's Gradio interface with MiniLM, FAISS and Qwen."""
import argparse
from html import escape

from explanations import ComparisonGenerator
from reviewradar import ASPECTS, SearchEngine, search, search_options


def evidence_html(restaurants, side_by_side=False):
    cards = []
    for position, restaurant in enumerate(restaurants, 1):
        details = []
        for aspect, properties in restaurant['evidence'].items():
            for prop in properties:
                status = 'insufficient evidence' if prop['status'] == 'unknown' else prop['status']
                preference = prop['property'] if prop['direction'] > 0 else 'avoid ' + prop['property']
                summary = escape(f'{aspect.title()} · {preference} · {status}')
                excerpts = []
                for direction in ('support', 'contradict'):
                    for row in prop[direction]:
                        excerpts.append(f"<blockquote>{escape(direction.title())} · {escape(row['excerpt'])}"
                                        f"<br><small>Review ID {escape(row['review_id'])}</small></blockquote>")
                details.append(f"<details><summary>{summary}</summary>{''.join(excerpts)}</details>")
        weights = restaurant['normalized_weights']
        if weights:
            breakdown = ', '.join(f'{escape(aspect.title())} {weight:.0%}'
                                  for aspect, weight in weights.items() if weight > 0)
            ranking = f"Evidence score {restaurant['score']:.2f} · {breakdown}"
        else:
            ranking = 'Ranked by review similarity because no requested aspect has a positive weight.'
        cards.append(f"<article><h3>{position}. {escape(restaurant['name'])}</h3>"
                     f"<p>{ranking}</p>{''.join(details)}</article>")
    if not cards:
        return '<p>No matching restaurants.</p>'
    content = ''.join(cards)
    if side_by_side:
        return ('<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr));'
                f'gap:1rem">{content}</div>')
    return content


def build_demo(engine, generator):
    import gradio as gr

    def find(query, cuisine, *weights):
        try:
            result = search(engine, query, cuisine, dict(zip(ASPECTS, weights, strict=True)))
        except ValueError as error:
            return f'<p>{escape(str(error))}</p>', '', [], ''
        results = result['weighted']
        count = result['candidates']
        return f'<p>{count} eligible restaurants</p>' + evidence_html(results), '', results[:2], ''

    def compare(top):
        return evidence_html(top, side_by_side=True) if len(top) >= 2 else '<p>Search for at least two matching restaurants.</p>'

    def explain(top):
        if len(top) < 2:
            return '<p>Search for at least two matching restaurants.</p>'
        try:
            claims = generator.compare(top)
        except (ValueError, OSError) as error:
            return f'<p>{escape(str(error))}</p>'
        return ''.join(f"<p><strong>{escape(row['restaurant'])}</strong>: {escape(row['claim'])}</p>"
                       f"<blockquote>{escape(row['excerpt'])}"
                       f"<br><small>Review ID {escape(row['review_id'])}</small></blockquote>" for row in claims)

    with gr.Blocks(title='ReviewRadar') as demo:
        gr.Markdown('# ReviewRadar\nSearch Philadelphia restaurants using historical Yelp reviews.')
        query = gr.Textbox(label='Dining preferences', value='quiet Italian restaurant with excellent food')
        cuisine = gr.Dropdown(['Auto', 'Any cuisine', *engine.cuisines], value='Auto', label='Cuisine')
        with gr.Row():
            weights = [gr.Slider(0, 5, value=1, step=1, label=aspect.title()) for aspect in ASPECTS]
        submit = gr.Button('Search restaurants', variant='primary')
        results = gr.HTML()
        with gr.Row():
            compare_button = gr.Button('Compare top two')
            explain_button = gr.Button('Generate cited Qwen explanation')
        comparison = gr.HTML()
        explanation = gr.HTML()
        top = gr.State([])
        inputs, outputs = [query, cuisine, *weights], [results, comparison, top, explanation]
        submit.click(find, inputs, outputs)
        query.submit(find, inputs, outputs)
        compare_button.click(compare, top, comparison)
        explain_button.click(explain, top, explanation)
    return demo


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    search_options(parser)
    parser.add_argument('--port', type=int, default=7860)
    parser.add_argument('--rag-model', default='Qwen/Qwen2.5-0.5B-Instruct')
    args = parser.parse_args()
    engine = SearchEngine(args.data, args.model, args.backend, args.local_only)
    generator = ComparisonGenerator(args.rag_model, args.local_only)
    build_demo(engine, generator).queue(default_concurrency_limit=1).launch(
        server_name='127.0.0.1', server_port=args.port, share=False)

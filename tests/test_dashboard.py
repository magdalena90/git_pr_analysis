"""Check dashboard animation values and repository filtering."""

import unittest
from unittest.mock import patch

import pandas as pd

import app


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame([
            {
                'source': 'first', 'merged_at': '2026-01-02T00:00:00Z',
                'user.login': 'Alex-Mackie', 'additions': 5, 'deletions': 2,
                'review_comment_count': 2, app.reviewers_column: "[{'login': 'Alex-Mackie'}]",
            },
            {
                'source': 'first', 'merged_at': '2026-01-04T00:00:00Z',
                'user.login': 'Alex-Mackie', 'additions': 7, 'deletions': 1,
                'review_comment_count': 3, app.reviewers_column: "[{'login': 'Alex-Mackie'}]",
            },
            {
                'source': 'second', 'merged_at': '2026-01-06T00:00:00Z',
                'user.login': 'another', 'additions': 4, 'deletions': 1,
                'review_comment_count': 1, app.reviewers_column: "[{'login': 'another'}]",
            },
        ])
        self.data_patch = patch.object(app, 'df_all_prs', self.data)
        self.data_patch.start()
        self.addCleanup(self.data_patch.stop)

    def test_user_frames_preserve_weights_and_stopped_markers(self):
        for weight, expected in [('pr_count', 2), ('lines_added', 12), ('net_lines', 9), ('comments', 5)]:
            with self.subTest(weight=weight):
                figure = app.plot_cumulative_prs_by_user(['first', 'second'], 2026, weight)
                self.assertEqual([frame.name for frame in figure.frames], ['1', '3', '5'])
                self.assertEqual(figure.data[0].name, 'Alex')
                line, marker = figure.frames[-1].data[:2]
                self.assertEqual(list(line.x), [1, 2, 3, 4])
                self.assertEqual(line.y[-1], expected)
                self.assertEqual(list(marker.x), [4])
                self.assertEqual(list(marker.y), [expected])
                self.assertEqual(list(marker.text), ['Alex'])

    def test_review_frames_and_repository_filter(self):
        figure = app.plot_cumulative_reviews_by_user(['first', 'second'], 2026)
        self.assertEqual(figure.data[0].name, 'Alex')
        line, marker = figure.frames[-1].data[:2]
        self.assertEqual(list(line.y), [0, 1, 1, 2])
        self.assertEqual(list(marker.x), [4])
        self.assertEqual(list(marker.y), [2])

        filtered = app.plot_cumulative_reviews_by_user(['first'], 2026)
        self.assertEqual(len(filtered.data), 2)
        self.assertEqual([frame.name for frame in filtered.frames], ['1', '3'])
        self.assertEqual(list(filtered.frames[-1].data[0].y), [0, 1, 1])

    def test_empty_selection_and_year(self):
        for plot in (app.plot_cumulative_prs_by_user, app.plot_cumulative_reviews_by_user):
            with self.subTest(plot=plot.__name__):
                self.assertFalse(plot([], 2026).frames)
                self.assertFalse(plot(['first'], 2025).frames)

    def test_repository_display_names_preserve_filter_values(self):
        dropdown = app.app.layout.children[1].children[0].children[1]
        for option in dropdown.options:
            self.assertEqual(option['label'], option['value'].removeprefix('Space-Intelligence/'))
        self.assertEqual(dropdown.value, app.repositories)

        self.data['source'] = self.data['source'].replace({
            'first': 'Space-Intelligence/first', 'second': 'other/first',
        })
        selection = ['Space-Intelligence/first', 'other/first']
        plots = (
            (app.plot_cumulative_prs, {}),
            (app.plot_cumulative_prs_by_user, {'year': 2026}),
            (app.plot_cumulative_reviews_by_user, {'year': 2026}),
        )
        for plot, options in plots:
            with self.subTest(plot=plot.__name__):
                figure = plot(selection, **options)
                self.assertIn('first + other/first', figure.layout.title.text)
                self.assertNotIn('Space-Intelligence/', figure.layout.title.text)
                filtered = plot(['Space-Intelligence/first'], **options)
                self.assertEqual([frame.name for frame in filtered.frames], ['1', '3'])


if __name__ == '__main__':
    unittest.main()

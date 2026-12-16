"""Dash dashboard for PR visualisations."""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, callback, dcc, html

# User aliases dictionary - map user.login to display names
user_aliases = {
    'Alex-Mackie': 'Alex',
    'DavidMc123': 'David',
    'KBodolai': 'Kristian',
    'SelenaGeo': 'Selena',
    'WillBriggs-SI': 'Will',
    'adamnoach': 'Adam',
    'aneeshnaik': 'Aneesh',
    'anna-fumagalli': 'Anna',
    'euan-si': 'Euan',
    'magdalena90': 'Magda',
    'natborn2': 'Nathan',
    'nestorSag': 'Nestor',
    'oliver-mcf': 'Oliver',
    'rob-webster-space-intelligence': 'Rob',
    'stearp': 'Steph',
    'stuartbrown4': 'Stuart',
    'wietzesuijker': 'Wietze',
    'benritchie': 'Ben',
    'stviaene-si': 'Stig',
    'jam3s-in-space': 'James',
    'harryC-space-intelligence': 'Harry',
    'dp-actions[bot]': 'copilot',
    'henryspeir': 'Henry',
    'racheltbsp': 'Rachel',
    'tford132': 'Tom Ford',
    'thomaslaraiasi': 'Thomas',
}

# Load data
data_dir = Path(__file__).resolve().parent / "data"
df_all_prs = pd.read_csv(data_dir / "all_prs_detailed_qgis.csv")

# Remove copilot entries
df_all_prs = df_all_prs[df_all_prs['user.login'] != 'dp-actions[bot]'].copy()

# Remove rows with additions>30_000 (I suspect these are errors)
df_all_prs = df_all_prs[df_all_prs['additions'] <= 30000].copy()

df_all_prs['source'] = df_all_prs['base.repo.full_name'].fillna(df_all_prs['base.repo.name'])
qgis_repositories = df_all_prs['source'].str.rsplit('/', n=1).str[-1].str.contains('qgis', case=False, na=False)
df_all_prs.loc[qgis_repositories, 'source'] = 'QGIS'
repositories = sorted(df_all_prs['source'].dropna().unique())
years = sorted(map(int, pd.to_datetime(df_all_prs['merged_at'], utc=True).dropna().dt.year.unique()), reverse=True)
reviewers_column = 'reviewers' if 'reviewers' in df_all_prs.columns else 'requested_reviewers'
review_label = 'PRs Reviewed' if reviewers_column == 'reviewers' else 'PRs with Review Requested'


def get_repository_label(repository):
    """Remove the organization prefix from a repository's display name."""
    return repository.removeprefix('Space-Intelligence/')


def get_plot_title_prefix(dataset_selection):
    """Generate plot title prefix from selected datasets."""
    if not dataset_selection or len(dataset_selection) == 0:
        return 'No Data'
    
    display_names = [get_repository_label(repo) for repo in dataset_selection]
    
    # Concatenate with ' + ' and add 'PRs' at the end
    if len(display_names) == 1:
        return f'{display_names[0]} PRs'
    else:
        return f'{" + ".join(display_names)} PRs'


def get_weight_label(weight_by):
    """Get the display label for the weight metric."""
    labels = {
        'pr_count': 'PRs',
        'lines_added': 'Lines Added',
        'net_lines': 'Net Lines Added',
        'comments': 'Comments'
    }
    return labels.get(weight_by, 'PRs')


def calculate_weight(df, weight_by):
    """Calculate weight for each row based on the selected metric."""
    if weight_by == 'pr_count':
        return 1
    elif weight_by == 'lines_added':
        return df['additions'].fillna(0)
    elif weight_by == 'net_lines':
        return (df['additions'].fillna(0) - df['deletions'].fillna(0))
    elif weight_by == 'comments':
        return df['review_comment_count'].fillna(0)
    else:
        return 1


def plot_cumulative_prs(dataset_selection, weight_by='pr_count'):
    """Create an animated plot showing cumulative PRs throughout the year."""
    # Select dataset - dataset_selection is now a list
    if not dataset_selection or len(dataset_selection) == 0:
        return go.Figure()
    
    # Filter data based on selected sources
    df = df_all_prs[df_all_prs['source'].isin(dataset_selection)].copy()
    plot_title_prefix = get_plot_title_prefix(dataset_selection)

    # Preprocess data
    df['merged_at'] = pd.to_datetime(df['merged_at'], utc=True)
    df_merged = df[df['merged_at'].notna()].copy()
    df_merged['year'] = df_merged['merged_at'].dt.year
    df_merged['day_of_year'] = df_merged['merged_at'].dt.dayofyear
    df_merged['date'] = df_merged['merged_at'].dt.date
    
    # Add weight column
    df_merged['weight'] = calculate_weight(df_merged, weight_by)

    # Calculate cumulative data
    cumulative_data = []
    available_years = sorted(df_merged['year'].unique())

    for year in available_years:
        year_df = df_merged[df_merged['year'] == year].copy()
        year_df = year_df.sort_values('merged_at')

        if len(year_df) == 0:
            continue

        max_day = year_df['day_of_year'].max()
        for day in range(1, max_day + 1):
            cumulative_count = year_df[year_df['day_of_year'] <= day]['weight'].sum()
            cumulative_data.append({
                'day_of_year': day,
                'cumulative_prs': cumulative_count,
                'year': str(year)
            })

    df_cumulative = pd.DataFrame(cumulative_data)

    if len(df_cumulative) == 0:
        return go.Figure()

    # Create figure with animation
    fig = go.Figure()

    # Get unique years
    years = df_cumulative['year'].unique()
    colors = {'2024': '#C26E75', '2025': '#9C4F58', '2026': '#75303B'}
    default_colors = ['#636EFA', '#EF553B', '#00CC96', '#AB63FA']

    # Add initial traces
    for i, year in enumerate(years):
        year_color = colors.get(year, default_colors[i % len(default_colors)])
        fig.add_trace(go.Scatter(
            x=[],
            y=[],
            mode='lines',
            name=year,
            line=dict(color=year_color, width=2),
            showlegend=True
        ))
        fig.add_trace(go.Scatter(
            x=[],
            y=[],
            mode='markers+text',
            name=year,
            marker=dict(size=12, color=year_color),
            text=[],
            textposition='middle right',
            textfont=dict(color=year_color, size=12, family='Avenir'),
            showlegend=False
        ))

    # Create frames
    frames = []
    max_day = int(df_cumulative['day_of_year'].max())

    for day in range(1, max_day + 1, 2):
        frame_data = []
        for i, year in enumerate(years):
            year_color = colors.get(year, default_colors[i % len(default_colors)])
            year_data = df_cumulative[df_cumulative['year'] == year]
            max_day_for_year = int(year_data['day_of_year'].max())

            year_data_up_to_day = year_data[year_data['day_of_year'] <= day]

            frame_data.append(go.Scatter(
                x=year_data_up_to_day['day_of_year'],
                y=year_data_up_to_day['cumulative_prs'],
                mode='lines',
                name=year,
                line=dict(color=year_color, width=2)
            ))

            if day <= max_day_for_year:
                current_point = year_data_up_to_day[year_data_up_to_day['day_of_year'] == day]
                if len(current_point) == 0:
                    current_point = year_data_up_to_day.iloc[[-1]] if len(year_data_up_to_day) > 0 else year_data_up_to_day
            else:
                current_point = year_data[year_data['day_of_year'] == max_day_for_year]

            if len(current_point) > 0:
                frame_data.append(go.Scatter(
                    x=current_point['day_of_year'],
                    y=current_point['cumulative_prs'],
                    mode='markers+text',
                    name=year,
                    marker=dict(size=12, color=year_color),
                    text=[year],
                    textposition='middle right',
                    textfont=dict(color=year_color, size=12, family='Avenir')
                ))
            else:
                frame_data.append(go.Scatter(x=[], y=[], mode='markers+text', text=[]))

        frames.append(go.Frame(data=frame_data, name=str(day)))

    fig.frames = frames

    weight_label = get_weight_label(weight_by)
    fig.update_layout(
        title=f'Cumulative {plot_title_prefix} through the year',
        xaxis_title='Month',
        yaxis_title=f'Cumulative {weight_label}',
        height=600,
        showlegend=True,
        font=dict(family='Space Grotesk', size=14),
        plot_bgcolor='white',
        paper_bgcolor='white',
        xaxis=dict(
            range=[0, 366],
            tickmode='array',
            tickvals=[1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335, 365],
            ticktext=['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec', 'Dec'],
            showgrid=True,
            gridcolor='#f0f0f0',
            showline=True,
            linecolor='#e0e0e0',
            linewidth=1
        ),
        yaxis=dict(
            range=[0, df_cumulative['cumulative_prs'].max() * 1.1],
            showgrid=True,
            gridcolor='#f0f0f0',
            showline=True,
            linecolor='#e0e0e0',
            linewidth=1
        ),
        updatemenus=[{
            'type': 'buttons',
            'showactive': False,
            'buttons': [
                {'label': 'Play', 'method': 'animate', 'args': [None, {
                    'frame': {'duration': 67, 'redraw': True},
                    'fromcurrent': True,
                    'mode': 'immediate'
                }]},
                {'label': 'Pause', 'method': 'animate', 'args': [[None], {
                    'frame': {'duration': 0, 'redraw': False},
                    'mode': 'immediate'
                }]}
            ]
        }],
        sliders=[{
            'steps': [
                {'args': [[f.name], {'frame': {'duration': 0, 'redraw': True}, 'mode': 'immediate'}],
                 'label': f'Day {f.name}', 'method': 'animate'}
                for f in fig.frames[::7]
            ],
            'active': 0,
            'x': 0.1,
            'len': 0.9,
            'xanchor': 'left',
            'y': 0,
            'yanchor': 'top'
        }]
    )

    return fig


def plot_cumulative_prs_by_user(dataset_selection, year=2026, weight_by='pr_count'):
    """Create an animated plot showing cumulative PRs throughout the year for each user."""
    # Select dataset - dataset_selection is now a list
    if not dataset_selection or len(dataset_selection) == 0:
        return go.Figure()
    
    # Filter data based on selected sources
    df = df_all_prs[df_all_prs['source'].isin(dataset_selection)].copy()
    
    # Get plot title without 'PRs' suffix for user comparison
    title_parts = get_plot_title_prefix(dataset_selection)
    # Remove ' PRs' from the end to add it back in the final title
    plot_title_prefix = title_parts.replace(' PRs', '')

    # Preprocess data
    df['merged_at'] = pd.to_datetime(df['merged_at'], utc=True)
    df_merged = df[df['merged_at'].notna()].copy()
    df_merged['year'] = df_merged['merged_at'].dt.year
    df_merged['day_of_year'] = df_merged['merged_at'].dt.dayofyear
    df_merged['date'] = df_merged['merged_at'].dt.date

    # Filter for specified year
    df_year = df_merged[df_merged['year'] == year].copy()

    if len(df_year) == 0:
        return go.Figure()

    # Apply user aliases
    df_year['user_display'] = df_year['user.login'].map(user_aliases).fillna(df_year['user.login'])
    
    # Add weight column
    df_year['weight'] = calculate_weight(df_year, weight_by)

    # Calculate cumulative data by user
    cumulative_data = []
    users = sorted(df_year['user_display'].unique())

    for user in users:
        user_df = df_year[df_year['user_display'] == user].copy()
        user_df = user_df.sort_values('merged_at')

        if len(user_df) == 0:
            continue

        max_day = user_df['day_of_year'].max()
        for day in range(1, max_day + 1):
            cumulative_count = user_df[user_df['day_of_year'] <= day]['weight'].sum()
            cumulative_data.append({
                'day_of_year': day,
                'cumulative_prs': cumulative_count,
                'user': user
            })

    df_cumulative = pd.DataFrame(cumulative_data)

    if len(df_cumulative) == 0:
        return go.Figure()

    # Identify top 8 users by final cumulative value
    n = 8
    final_values = df_cumulative.groupby('user')['cumulative_prs'].max().sort_values(ascending=False)
    top_n_users = set(final_values.head(n).index)

    # Create figure with animation
    fig = go.Figure()

    # Get unique users
    users = df_cumulative['user'].unique()

    # Generate distinct colors for each user
    import plotly.express as px
    color_palette = px.colors.qualitative.Plotly + px.colors.qualitative.Set2 + px.colors.qualitative.Pastel
    colors = {user: color_palette[i % len(color_palette)] for i, user in enumerate(users)}

    # Add initial traces
    for user in users:
        user_color = colors[user]
        fig.add_trace(go.Scatter(
            x=[],
            y=[],
            mode='lines',
            name=user,
            line=dict(color=user_color, width=2),
            showlegend=True,
            hovertemplate=f'<b>{user}</b><br>Cumulative PRs: %{{y}}<extra></extra>'
        ))
        show_text = user in top_n_users
        fig.add_trace(go.Scatter(
            x=[],
            y=[],
            mode='markers+text' if show_text else 'markers',
            name=user,
            marker=dict(size=10, color=user_color),
            text=[],
            textposition='middle right' if show_text else None,
            textfont=dict(color=user_color, size=14, family='Avenir') if show_text else None,
            showlegend=False,
            hovertemplate=f'<b>{user}</b><br>Cumulative PRs: %{{y}}<extra></extra>'
        ))

    # Create frames
    frames = []
    max_day = int(df_cumulative['day_of_year'].max())
    user_series = {
        user: (group['day_of_year'].to_numpy(), group['cumulative_prs'].to_numpy())
        for user, group in df_cumulative.groupby('user', sort=False)
    }

    for day in range(1, max_day + 1, 2):
        frame_data = []
        for user in users:
            user_days, user_values = user_series[user]
            point_count = min(day, len(user_days))

            frame_data.append(go.Scatter(
                x=user_days[:point_count],
                y=user_values[:point_count]
            ))

            if point_count:
                show_text = user in top_n_users
                frame_data.append(go.Scatter(
                    x=user_days[point_count - 1:point_count],
                    y=user_values[point_count - 1:point_count],
                    text=[user] if show_text else []
                ))
            else:
                frame_data.append(go.Scatter(x=[], y=[], text=[]))

        frames.append(go.Frame(data=frame_data, name=str(day)))

    fig.frames = frames

    weight_label = get_weight_label(weight_by)
    fig.update_layout(
        title=f'Cumulative {plot_title_prefix} PRs by User ({year})',
        xaxis_title='Month',
        yaxis_title=f'Cumulative {weight_label}',
        height=600,
        showlegend=True,
        font=dict(family='Space Grotesk', size=14),
        plot_bgcolor='white',
        paper_bgcolor='white',
        xaxis=dict(
            range=[0, 366],
            tickmode='array',
            tickvals=[1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335, 365],
            ticktext=['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec', 'Dec'],
            showgrid=True,
            gridcolor='#f0f0f0',
            showline=True,
            linecolor='#e0e0e0',
            linewidth=1
        ),
        yaxis=dict(
            range=[0, df_cumulative['cumulative_prs'].max() * 1.1],
            showgrid=True,
            gridcolor='#f0f0f0',
            showline=True,
            linecolor='#e0e0e0',
            linewidth=1
        ),
        updatemenus=[{
            'type': 'buttons',
            'showactive': False,
            'buttons': [
                {'label': 'Play', 'method': 'animate', 'args': [None, {
                    'frame': {'duration': 90, 'redraw': True},
                    'fromcurrent': True,
                    'mode': 'immediate'
                }]},
                {'label': 'Pause', 'method': 'animate', 'args': [[None], {
                    'frame': {'duration': 0, 'redraw': False},
                    'mode': 'immediate'
                }]}
            ]
        }],
        sliders=[{
            'steps': [
                {'args': [[f.name], {'frame': {'duration': 0, 'redraw': True}, 'mode': 'immediate'}],
                 'label': f'Day {f.name}', 'method': 'animate'}
                for f in fig.frames[::7]
            ],
            'active': 0,
            'x': 0.1,
            'len': 0.9,
            'xanchor': 'left',
            'y': 0,
            'yanchor': 'top'
        }]
    )

    return fig


def plot_cumulative_reviews_by_user(dataset_selection, year=2025):
    """Create an animated plot showing cumulative reviews throughout the year for each user."""
    import ast
    
    # Select dataset
    if not dataset_selection or len(dataset_selection) == 0:
        return go.Figure()
    
    # Filter data based on selected sources
    df = df_all_prs[df_all_prs['source'].isin(dataset_selection)].copy()
    
    # Get plot title without 'PRs' suffix
    title_parts = get_plot_title_prefix(dataset_selection)
    plot_title_prefix = title_parts.replace(' PRs', '')

    # Preprocess data
    df['merged_at'] = pd.to_datetime(df['merged_at'], utc=True)
    df_merged = df[df['merged_at'].notna()].copy()
    df_merged['year'] = df_merged['merged_at'].dt.year
    df_merged['day_of_year'] = df_merged['merged_at'].dt.dayofyear
    df_merged['date'] = df_merged['merged_at'].dt.date

    # Filter for specified year
    df_year = df_merged[df_merged['year'] == year].copy()

    if len(df_year) == 0:
        return go.Figure()

    # Parse reviewer lists and expand rows
    review_records = []
    for _, row in df_year.iterrows():
        reviewers_str = row[reviewers_column]
        if pd.isna(reviewers_str) or reviewers_str == '[]':
            continue
        
        try:
            reviewers_list = ast.literal_eval(reviewers_str)
            if isinstance(reviewers_list, list) and len(reviewers_list) > 0:
                for reviewer_dict in reviewers_list:
                    if isinstance(reviewer_dict, dict) and 'login' in reviewer_dict:
                        review_records.append({
                            'reviewer_login': reviewer_dict['login'],
                            'merged_at': row['merged_at'],
                            'day_of_year': row['day_of_year'],
                            'date': row['date']
                        })
        except (ValueError, SyntaxError):
            continue
    
    if len(review_records) == 0:
        return go.Figure()
    
    df_reviews = pd.DataFrame(review_records)
    
    # Apply user aliases
    df_reviews['user_display'] = df_reviews['reviewer_login'].map(user_aliases).fillna(df_reviews['reviewer_login'])
    
    # Calculate cumulative data by reviewer
    cumulative_data = []
    users = sorted(df_reviews['user_display'].unique())

    for user in users:
        user_df = df_reviews[df_reviews['user_display'] == user].copy()
        user_df = user_df.sort_values('merged_at')

        if len(user_df) == 0:
            continue

        max_day = user_df['day_of_year'].max()
        for day in range(1, max_day + 1):
            cumulative_count = len(user_df[user_df['day_of_year'] <= day])
            cumulative_data.append({
                'day_of_year': day,
                'cumulative_reviews': cumulative_count,
                'user': user
            })

    df_cumulative = pd.DataFrame(cumulative_data)

    if len(df_cumulative) == 0:
        return go.Figure()

    # Identify top 8 users by final cumulative value
    n = 8
    final_values = df_cumulative.groupby('user')['cumulative_reviews'].max().sort_values(ascending=False)
    top_n_users = set(final_values.head(n).index)

    # Create figure with animation
    fig = go.Figure()

    # Get unique users
    users = df_cumulative['user'].unique()

    # Generate distinct colors for each user
    import plotly.express as px
    color_palette = px.colors.qualitative.Plotly + px.colors.qualitative.Set2 + px.colors.qualitative.Pastel
    colors = {user: color_palette[i % len(color_palette)] for i, user in enumerate(users)}

    # Add initial traces
    for user in users:
        user_color = colors[user]
        fig.add_trace(go.Scatter(
            x=[],
            y=[],
            mode='lines',
            name=user,
            line=dict(color=user_color, width=2),
            showlegend=True,
            hovertemplate=f'<b>{user}</b><br>{review_label}: %{{y}}<extra></extra>'
        ))
        show_text = user in top_n_users
        fig.add_trace(go.Scatter(
            x=[],
            y=[],
            mode='markers+text' if show_text else 'markers',
            name=user,
            marker=dict(size=10, color=user_color),
            text=[],
            textposition='middle right' if show_text else None,
            textfont=dict(color=user_color, size=14, family='Avenir') if show_text else None,
            showlegend=False,
            hovertemplate=f'<b>{user}</b><br>{review_label}: %{{y}}<extra></extra>'
        ))

    # Create frames
    frames = []
    max_day = int(df_cumulative['day_of_year'].max())
    user_series = {
        user: (group['day_of_year'].to_numpy(), group['cumulative_reviews'].to_numpy())
        for user, group in df_cumulative.groupby('user', sort=False)
    }

    for day in range(1, max_day + 1, 2):
        frame_data = []
        for user in users:
            user_days, user_values = user_series[user]
            point_count = min(day, len(user_days))

            frame_data.append(go.Scatter(
                x=user_days[:point_count],
                y=user_values[:point_count]
            ))

            if point_count:
                show_text = user in top_n_users
                frame_data.append(go.Scatter(
                    x=user_days[point_count - 1:point_count],
                    y=user_values[point_count - 1:point_count],
                    text=[user] if show_text else []
                ))
            else:
                frame_data.append(go.Scatter(x=[], y=[], text=[]))

        frames.append(go.Frame(data=frame_data, name=str(day)))

    fig.frames = frames

    fig.update_layout(
        title=f'Cumulative {plot_title_prefix} {review_label} by User ({year})',
        xaxis_title='Month',
        yaxis_title=f'Cumulative {review_label}',
        height=600,
        showlegend=True,
        font=dict(family='Space Grotesk', size=14),
        plot_bgcolor='white',
        paper_bgcolor='white',
        xaxis=dict(
            range=[0, 366],
            tickmode='array',
            tickvals=[1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335, 365],
            ticktext=['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec', 'Dec'],
            showgrid=True,
            gridcolor='#f0f0f0',
            showline=True,
            linecolor='#e0e0e0',
            linewidth=1
        ),
        yaxis=dict(
            range=[0, df_cumulative['cumulative_reviews'].max() * 1.1],
            showgrid=True,
            gridcolor='#f0f0f0',
            showline=True,
            linecolor='#e0e0e0',
            linewidth=1
        ),
        updatemenus=[{
            'type': 'buttons',
            'showactive': False,
            'buttons': [
                {'label': 'Play', 'method': 'animate', 'args': [None, {
                    'frame': {'duration': 70, 'redraw': True},
                    'fromcurrent': True,
                    'mode': 'immediate'
                }]},
                {'label': 'Pause', 'method': 'animate', 'args': [[None], {
                    'frame': {'duration': 0, 'redraw': False},
                    'mode': 'immediate'
                }]}
            ]
        }],
        sliders=[{
            'steps': [
                {'args': [[f.name], {'frame': {'duration': 0, 'redraw': True}, 'mode': 'immediate'}],
                 'label': f'Day {f.name}', 'method': 'animate'}
                for f in fig.frames[::7]
            ],
            'active': 0,
            'x': 0.1,
            'len': 0.9,
            'xanchor': 'left',
            'y': 0,
            'yanchor': 'top'
        }]
    )

    return fig


# Initialize the Dash app
external_stylesheets = ['https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&display=swap']
app = Dash(__name__, external_stylesheets=external_stylesheets)

app.layout = html.Div([
    html.H1("PR Visualisations Dashboard", style={'textAlign': 'center', 'fontFamily': 'Space Grotesk'}),

    html.Div([
        html.Div([
            html.Label("Repositories:", style={'fontWeight': 'bold', 'fontFamily': 'Avenir', 'marginBottom': '10px', 'display': 'block'}),
            dcc.Dropdown(
                id='datasets',
                options=[{'label': get_repository_label(repo), 'value': repo} for repo in repositories],
                value=repositories,
                multi=True,
                style={'width': '350px', 'fontFamily': 'Avenir'}
            ),
        ], style={'display': 'inline-block', 'marginRight': '40px', 'fontFamily': 'Avenir', 'verticalAlign': 'top'}),

        html.Div([
            html.Label("Year:", style={'fontWeight': 'bold', 'fontFamily': 'Avenir'}),
            dcc.Dropdown(
                id='year-dropdown',
                options=[{'label': str(year), 'value': year} for year in years],
                value=years[0] if years else None,
                clearable=False,
                style={'width': '120px', 'fontFamily': 'Avenir'}
            ),
        ], style={'display': 'inline-block', 'marginRight': '40px', 'verticalAlign': 'top'}),

        html.Div([
            html.Label("Weight By:", style={'fontWeight': 'bold', 'fontFamily': 'Avenir'}),
            dcc.Dropdown(
                id='weight-dropdown',
                options=[
                    {'label': 'PR Count', 'value': 'pr_count'},
                    {'label': 'Number of Lines Added', 'value': 'lines_added'},
                    {'label': 'Net Number of Lines Added', 'value': 'net_lines'},
                    {'label': 'Review Comments', 'value': 'comments'}
                ],
                value='pr_count',
                style={'width': '350px', 'fontFamily': 'Avenir'}
            ),
        ], style={'display': 'inline-block', 'marginRight': '40px', 'fontFamily': 'Avenir', 'verticalAlign': 'top'}),

        html.Div([
            html.Button(
                'Update Visualisations',
                id='update-button',
                n_clicks=0,
                style={
                    'fontFamily': 'Avenir',
                    'fontWeight': 'bold',
                    'padding': '10px 18px',
                    'cursor': 'pointer'
                }
            ),
        ], style={'display': 'inline-block', 'verticalAlign': 'top', 'paddingTop': '21px'}),
    ], style={'margin': '20px', 'fontFamily': 'Avenir'}),

    html.Div([
        dcc.Graph(id='year-comparison-graph'),
    ]),

    html.Div([
        dcc.Graph(id='user-comparison-graph'),
    ]),

    html.Div([
        dcc.Graph(id='reviews-comparison-graph'),
    ]),
], style={'fontFamily': 'Avenir'})


@callback(
    Output('year-comparison-graph', 'figure'),
    Output('user-comparison-graph', 'figure'),
    Output('reviews-comparison-graph', 'figure'),
    Input('update-button', 'n_clicks'),
    State('datasets', 'value'),
    State('year-dropdown', 'value'),
    State('weight-dropdown', 'value')
)
def update_visualisations(n_clicks, dataset_selection, year, weight_by):
    """Update all visualisations only after the update button is clicked."""
    year_graph = plot_cumulative_prs(dataset_selection, weight_by)
    user_graph = plot_cumulative_prs_by_user(dataset_selection, year=year, weight_by=weight_by)
    reviews_graph = plot_cumulative_reviews_by_user(dataset_selection, year=year)
    return year_graph, user_graph, reviews_graph


if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 8050))
    app.run(host='0.0.0.0', port=port, debug=True)


"""Power Flow Analyzer - Line Loading Chart"""

import matplotlib.pyplot as plt
import matplotlib
matplotlib.use('Agg')

import numpy as np
from typing import Optional, Tuple
from io import BytesIO

from ..models.network import NetworkModel
from ..utils.constants import LOADING_WARNING, LOADING_CRITICAL


class LoadingChart:
    """
    Generate line/transformer loading charts.
    """
    
    def __init__(self, network: NetworkModel):
        self._network = network
    
    def create_line_loading_chart(
        self,
        figsize: Tuple[int, int] = (12, 6),
        top_n: Optional[int] = None
    ) -> plt.Figure:
        """
        Create line loading bar chart.
        
        Args:
            figsize: Figure size
            top_n: Show only top N most loaded lines
            
        Returns:
            Matplotlib Figure object
        """
        results = self._network.results
        if results is None or not results.converged:
            fig, ax = plt.subplots(figsize=figsize)
            ax.text(0.5, 0.5, 'No results available',
                   ha='center', va='center', fontsize=14)
            return fig
        
        line_results = results.line_results
        if line_results is None or len(line_results) == 0:
            fig, ax = plt.subplots(figsize=figsize)
            ax.text(0.5, 0.5, 'No line results available',
                   ha='center', va='center', fontsize=14)
            return fig
        
        lines = self._network.get_all_lines()
        
        # Create DataFrame with loading
        loading_data = []
        for idx in line_results.index:
            from_bus = lines.loc[idx, 'from_bus']
            to_bus = lines.loc[idx, 'to_bus']
            loading = line_results.loc[idx, 'loading_percent']
            loading_data.append({
                'line': f"{from_bus}-{to_bus}",
                'loading': loading,
                'idx': idx
            })
        
        loading_df = pd.DataFrame(loading_data)
        loading_df = loading_df.sort_values('loading', ascending=True)
        
        if top_n:
            loading_df = loading_df.tail(top_n)
        
        # Create figure
        fig, ax = plt.subplots(figsize=figsize)
        
        # Colors based on loading level
        colors = []
        for loading in loading_df['loading']:
            if loading >= LOADING_CRITICAL:
                colors.append('#f38ba8')  # Red - overloaded
            elif loading >= LOADING_WARNING:
                colors.append('#fab387')  # Orange - warning
            else:
                colors.append('#a6e3a1')  # Green - normal
        
        # Create horizontal bar chart
        y_pos = range(len(loading_df))
        bars = ax.barh(y_pos, loading_df['loading'], color=colors, edgecolor='white')
        
        # Add limit lines
        ax.axvline(x=LOADING_WARNING, color='#fab387', linestyle='--', 
                  linewidth=2, label=f'Warning ({LOADING_WARNING}%)')
        ax.axvline(x=LOADING_CRITICAL, color='#f38ba8', linestyle='--',
                  linewidth=2, label=f'Critical ({LOADING_CRITICAL}%)')
        
        # Labels
        ax.set_xlabel('Loading (%)', fontsize=12)
        ax.set_ylabel('Line', fontsize=12)
        ax.set_title('Line Loading', fontsize=14, fontweight='bold')
        ax.set_yticks(y_pos)
        ax.set_yticklabels(loading_df['line'])
        
        # Add percentage labels on bars
        for i, (loading, bar) in enumerate(zip(loading_df['loading'], bars)):
            ax.text(loading + 1, i, f'{loading:.1f}%', 
                   va='center', fontsize=9, color='#cdd6f4')
        
        # Legend
        ax.legend(loc='lower right')
        
        # Grid
        ax.grid(True, axis='x', alpha=0.3)
        ax.set_axisbelow(True)
        
        # X-axis limit
        ax.set_xlim(0, max(110, loading_df['loading'].max() + 10))
        
        plt.tight_layout()
        return fig
    
    def create_transformer_loading_chart(
        self,
        figsize: Tuple[int, int] = (10, 6)
    ) -> plt.Figure:
        """
        Create transformer loading bar chart.
        
        Returns:
            Matplotlib Figure object
        """
        results = self._network.results
        if results is None or not results.converged:
            fig, ax = plt.subplots(figsize=figsize)
            ax.text(0.5, 0.5, 'No results available',
                   ha='center', va='center', fontsize=14)
            return fig
        
        trafo_results = results.trafo_results
        if trafo_results is None or len(trafo_results) == 0:
            fig, ax = plt.subplots(figsize=figsize)
            ax.text(0.5, 0.5, 'No transformer results',
                   ha='center', va='center', fontsize=14)
            return fig
        
        trafos = self._network.get_all_transformers()
        
        # Create figure
        fig, ax = plt.subplots(figsize=figsize)
        
        # Data
        trafo_names = [f"T{idx}" for idx in trafo_results.index]
        loadings = trafo_results['loading_percent'].values
        
        # Colors
        colors = []
        for loading in loadings:
            if loading >= LOADING_CRITICAL:
                colors.append('#f38ba8')
            elif loading >= LOADING_WARNING:
                colors.append('#fab387')
            else:
                colors.append('#a6e3a1')
        
        # Create bar chart
        ax.bar(trafo_names, loadings, color=colors, edgecolor='white')
        
        # Limit lines
        ax.axhline(y=LOADING_WARNING, color='#fab387', linestyle='--', linewidth=2)
        ax.axhline(y=LOADING_CRITICAL, color='#f38ba8', linestyle='--', linewidth=2)
        
        # Labels
        ax.set_xlabel('Transformer', fontsize=12)
        ax.set_ylabel('Loading (%)', fontsize=12)
        ax.set_title('Transformer Loading', fontsize=14, fontweight='bold')
        
        # Grid
        ax.grid(True, axis='y', alpha=0.3)
        ax.set_axisbelow(True)
        
        plt.tight_layout()
        return fig
    
    def save_chart(self, fig: plt.Figure, path: str, dpi: int = 150):
        """Save chart to file."""
        fig.savefig(path, dpi=dpi, bbox_inches='tight',
                   facecolor='#1e1e2e', edgecolor='none')
        plt.close(fig)


# Need to import pandas at the top
import pandas as pd

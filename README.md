# 📈 Economic Data Dashboard

A Streamlit-based dashboard for visualizing economic and market data collected by the econometrics pipeline.

## Features

### 📊 **Overview Page**
- Key economic indicators summary (Fed Funds Rate, Unemployment, etc.)
- Key market indicators summary (S&P 500, VIX, etc.)
- Quick recent trend charts

### 📈 **Economic Indicators**
- **Federal Funds Rate**: Daily and monthly trends
- **Unemployment Rate**: Historical trend analysis
- **Consumer Price Index**: CPI values and year-over-year inflation

### 📊 **Market Data**
- **S&P 500**: Index performance with daily returns
- **VIX**: Volatility index with risk level indicators
- **Treasury Yields**: Current yield curve and historical trends

### 🔍 **Data Status**
- Real-time data availability monitoring
- Database connection status
- Cache management

## Quick Start

### 1. Install Dependencies
```bash
cd economic-dashboard
pip install -r requirements.txt
```

### 2. Configure Environment
Create a `.env` file or set environment variable:
```bash
export DATABASE_URL="postgresql://username:password@host:port/database"
```

### 3. Run Dashboard
```bash
streamlit run app.py
```

The dashboard will open in your browser at `http://localhost:8501`

## Configuration

### Environment Variables
- `DATABASE_URL`: PostgreSQL connection string (required)

### Dashboard Settings
Edit `config.py` to customize:
- Chart themes and colors
- Cache settings (default: 5 minutes)
- Dashboard title and styling

## Architecture

```
economic-dashboard/
├── app.py                    # Main Streamlit application
├── config.py                 # Configuration settings
├── data_loader.py            # Database query functions
├── charts/                   # Chart components
│   ├── economic_indicators.py
│   └── market_data.py
├── requirements.txt          # Dependencies
└── README.md                 # This file
```

## Data Sources

The dashboard connects to your PostgreSQL database and visualizes data from these tables:
- `daily_federal_funds_rate`
- `federal_funds_rate`
- `unemployment_rate`
- `sp500_index`
- `vix_index`
- `fred_treasury_yields`
- `consumer_price_index`

## Interactive Features

### Navigation
- **Sidebar navigation** between different pages
- **Data refresh button** to clear cache and reload data
- **Multi-select controls** for customizing Treasury yield displays

### Charts
- **Zoom and pan** on all Plotly charts
- **Hover information** showing detailed data points
- **Date range filtering** (coming soon)
- **Export capabilities** (PNG, SVG, PDF)

## Customization

### Adding New Charts
1. Create chart function in appropriate `/charts/` module
2. Add data loader function in `data_loader.py`
3. Integrate into main app pages in `app.py`

### Styling
- Modify color scheme in `config.py`
- Update chart templates and themes
- Customize Streamlit theme via `.streamlit/config.toml`

## Troubleshooting

### Common Issues

**"DATABASE_URL environment variable not set"**
- Set the DATABASE_URL environment variable
- Or create a `.env` file with DATABASE_URL

**"No data available"**
- Check database connection
- Verify data collection pipeline is running
- Check "Data Status" page for detailed diagnostics

**Charts not displaying**
- Check browser console for JavaScript errors
- Try refreshing the page
- Clear browser cache

### Performance Tips
- Data is cached for 5 minutes by default
- Use "Refresh Data" button to force reload
- Large datasets are limited to recent records for performance

## Development

### Local Development
```bash
# Install in development mode
pip install -r requirements.txt

# Run with debug logging
STREAMLIT_LOGGER_LEVEL=debug streamlit run app.py

# Enable hot reloading
streamlit run app.py --server.runOnSave true
```

### Adding New Features
1. Fork/clone the repository
2. Create feature branch
3. Add new chart components or data loaders
4. Test with your database
5. Submit pull request

## Dependencies

- **streamlit**: Web dashboard framework
- **plotly**: Interactive charting
- **pandas**: Data manipulation
- **psycopg2-binary**: PostgreSQL connector
- **python-dotenv**: Environment variable management

## License

This dashboard is part of the econometrics data collection project.
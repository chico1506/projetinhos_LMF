import pandas as pd
import yfinance as yf
import seaborn as sns
import matplotlib.pyplot as plt


def define_tickers() -> dict:
    return {
        'EURUSD': 'EURUSD=X',
        'GBPUSD': 'GBPUSD=X',
        'JPYUSD': 'JPYUSD=X',
        'AUDUSD': 'AUDUSD=X',
        'CADUSD': 'CADUSD=X',
        'CHFUSD': 'CHFUSD=X',
        'MXNUSD': 'MXNUSD=X',
        'BRLUSD': 'BRLUSD=X',
        'Gold': 'GC=F',
        'Bitcoin': 'BTC-USD'
    }


def download_data(tickers: dict) -> pd.DataFrame:
    data = yf.download(list(tickers.values()), period="1y")['Close']
    return data


def fix_index_type(data: pd.DataFrame) -> pd.DataFrame:
    data.index = data.index.date
    return data


def rename_columns(data: pd.DataFrame, tickers: dict) -> pd.DataFrame:
    data.columns = list(tickers.keys())
    return data


def fill_missing_data(data: pd.DataFrame) -> pd.DataFrame:
    data.ffill(inplace=True)
    data.dropna(inplace=True)
    return data


def calculate_returns(data: pd.DataFrame) -> pd.DataFrame:
    return data.pct_change().dropna()


def calculate_correlation_matrix(pct_returns: pd.DataFrame) -> pd.DataFrame:
    return pct_returns.corr()


def save_into_file(df: pd.DataFrame, file_name: str) -> None:
    df.to_excel(f"./output/{file_name}.xlsx")


def plot_and_save_heatmap(correlation_matrix: pd.DataFrame, file_path: str) -> None:
    # Increase figure size for better readability
    plt.figure(figsize=(16, 6))

    # Create the heatmap with specific colormap range, title, and annotation
    heatmap = sns.heatmap(correlation_matrix, annot=True, vmin=-1, vmax=1, cmap='RdYlGn', fmt=".2f", linewidths=0.5)
    heatmap.set_title('Correlation Heatmap', fontdict={'fontsize': 16}, pad=12)

    # Save the heatmap
    plt.savefig(file_path)
    plt.close()


def main():
    tickers = define_tickers()

    data = download_data(tickers)
    data = fix_index_type(data)
    data = rename_columns(data, tickers)
    data = fill_missing_data(data)

    pct_returns = calculate_returns(data)
    correlation_matrix = calculate_correlation_matrix(pct_returns)

    save_into_file(data, 'stocks-data')
    save_into_file(pct_returns, 'daily-returns')
    save_into_file(correlation_matrix, 'correlation-matrix')

    # Plot and save heatmap
    plot_and_save_heatmap(correlation_matrix,
                          "./output/correlation_heatmap.png")


if __name__ == "__main__":
    main()

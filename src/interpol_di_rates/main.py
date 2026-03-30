import pandas as pd
import requests
from bs4 import BeautifulSoup
import urllib3
from datetime import datetime, timedelta
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import interp1d


def load_holiday_data(file_path: str) -> pd.DataFrame:
    # Load the holiday data and filter valid dates
    holidays = pd.read_excel(file_path)
    holidays = holidays[pd.to_datetime(holidays['Data'], errors='coerce').notna()]
    holidays['Data'] = pd.to_datetime(holidays['Data'])
    return holidays


def get_first_business_day(year: int, month: int, holidays: pd.DataFrame) -> datetime:
    # Calculate the first business day of the month, excluding weekends and holidays
    date = datetime(year, month, 1)
    while date.weekday() >= 5 or date in holidays['Data'].values:
        date += timedelta(days=1)
    return date


def fetch_bmf_table(url: str) -> pd.DataFrame:
    # Fetch and parse BMF data from the webpage
    response = requests.get(url, verify=False)
    soup = BeautifulSoup(response.content, 'html.parser')
    table = soup.find("table", id="tblDadosAjustes")
    rows = [row.text.split('\n') for row in table.find_all('tr')]
    df = pd.DataFrame(rows).drop([0, 5, 6, 7], axis=1)
    df.columns = ['Contrato', 'vencimento', 'AjusteAnterior', 'AjusteAtual']
    df['vencimento'] = df['vencimento'].str.strip()
    return df.reset_index(drop=True)


def filter_di1_data(df: pd.DataFrame) -> pd.DataFrame:
    # Extract DI1 contract data
    start = df[df['Contrato'].str.contains("DI1", na=False)].index[0]
    end = df[df['Contrato'].str.contains("DOL", na=False)].index[0]
    df_di1 = df.iloc[start:end].copy()
    df_di1.rename(columns={'AjusteAnterior': 'AjAntDI1', 'AjusteAtual': 'AjAtualDI1'}, inplace=True)
    return df_di1


def parse_expiration_date(df: pd.DataFrame, month_dict: dict, holidays: pd.DataFrame) -> pd.DataFrame:
    # Parse the expiration date and calculate business days remaining
    df['Mes'] = df['vencimento'].apply(lambda x: month_dict.get(x[0], None))
    df['Ano'] = df['vencimento'].apply(lambda x: int('20' + x[1:]) if x[1:].isdigit() else None)
    df['DataVencimento'] = df.apply(
        lambda row: get_first_business_day(row['Ano'], row['Mes'], holidays)
        if row['Ano'] and row['Mes'] else None, axis=1)
    return df


def calculate_business_days_remaining(df: pd.DataFrame, today: datetime, holidays: pd.DataFrame) -> pd.DataFrame:
    start_date = np.datetime64(today, 'D')
    holiday_dates = holidays['Data'].values.astype('datetime64[D]')

    # Inclui o dia de hoje OU o vencimento na contagem
    df['DiasUteisRestantes'] = df['DataVencimento'].apply(
        lambda date: np.busday_count(start_date, np.datetime64(date, 'D'), holidays=holiday_dates) + 0 # AJUSTAR COM +1 OU 0. +1 se ainda não atualizou no site o ajuste de hoje e 0 se já atualizou no site o ajuste de hj
        if pd.notnull(date) else None)

    df['DiasUteisRestantes'] = pd.to_numeric(df['DiasUteisRestantes'], errors='coerce')
    return df


def clean_and_convert_data(df: pd.DataFrame) -> pd.DataFrame:
    # Clean and convert data to numeric values
    df.drop(columns='Contrato', inplace=True)
    df = df.replace('\\.', '', regex=True).replace(',', '.', regex=True)
    df[['AjAntDI1', 'AjAtualDI1']] = df[['AjAntDI1', 'AjAtualDI1']].apply(pd.to_numeric)
    return df


def calculate_interest_rate(df: pd.DataFrame) -> pd.DataFrame:
    # Calculate interest rate based on remaining days and adjustment data
    df['Taxa'] = np.where(
        (df['AjAtualDI1'] > 0) & (df['DiasUteisRestantes'] > 0),
        (100000 / df['AjAtualDI1']) ** (252 / df['DiasUteisRestantes']) - 1,
        np.nan
    ) * 100
    return df


def save_to_excel(df: pd.DataFrame, file_path: str) -> None:
    df.to_excel(file_path, sheet_name='dados', index=False)


def plot_interpolation_curve(df: pd.DataFrame) -> None:
    # Plot interpolated interest rate curve
    df_clean = df.dropna(subset=['DiasUteisRestantes', 'Taxa']).sort_values('DiasUteisRestantes')
    x, y = df_clean['DiasUteisRestantes'], df_clean['Taxa']
    interp_function = interp1d(x, y, kind='cubic')
    x_new = np.linspace(x.min(), x.max(), num=500)
    y_new = interp_function(x_new)

    plt.figure(figsize=(10, 6))
    plt.plot(x, y, 'o', label='Original Data')
    plt.plot(x_new, y_new, '-', label='Interpolated Curve')
    plt.xlabel('Business Days Remaining')
    plt.ylabel('Interest Rate (%)')
    plt.title('Interest Rate Interpolation Curve')
    plt.legend()
    plt.grid(True)
    plt.savefig("./output/interpolate_di_rates.png")
    plt.show()


def main():
    # Main workflow execution
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    holidays = load_holiday_data("./static/feriados_nacionais.xlsx")
    today = datetime.today()

    url = "https://www2.bmf.com.br/pages/portal/bmfbovespa/lumis/lum-ajustes-do-pregao-ptBR.asp"
    df = fetch_bmf_table(url)

    df_di1 = filter_di1_data(df)
    month_dict = {"F": 1, "G": 2, "H": 3, "J": 4, "K": 5, "M": 6, "N": 7, "Q": 8, "U": 9, "V": 10, "X": 11, "Z": 12}
    df_di1 = parse_expiration_date(df_di1, month_dict, holidays)
    df_di1 = calculate_business_days_remaining(df_di1, today, holidays)
    df_di1 = clean_and_convert_data(df_di1)
    df_di1 = calculate_interest_rate(df_di1)

    save_to_excel(df_di1, "./output/DadosPUsAjustes_DI1.xlsx")
    plot_interpolation_curve(df_di1)


if __name__ == "__main__":
    main()

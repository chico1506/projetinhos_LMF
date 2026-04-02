import io
import zipfile
import xml.etree.ElementTree as ET
import pandas as pd
import requests
import urllib3
from datetime import datetime, timedelta
import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import interp1d

_B3_NS = "{urn:bvmf.217.01.xsd}"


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


def fetch_b3_di1_data(ref_date: datetime) -> tuple[pd.DataFrame, datetime]:
    # Fetch DI1 settlement data from B3's ZIP endpoint.
    # Tries ref_date and up to 4 prior days in case market was closed.
    for delta in range(5):
        date = ref_date - timedelta(days=delta)
        yymmdd = date.strftime("%y%m%d")
        url = f"https://www.b3.com.br/pesquisapregao/download?filelist=SPRD{yymmdd}.zip"

        resp = requests.get(url, verify=False, timeout=(5, 30))
        if resp.status_code != 200 or len(resp.content) < 1024:
            continue

        # Response is a nested ZIP: outer ZIP -> inner ZIP -> XML
        try:
            with zipfile.ZipFile(io.BytesIO(resp.content)) as outer_zip:
                inner_zip_bytes = outer_zip.read(outer_zip.namelist()[0])

            with zipfile.ZipFile(io.BytesIO(inner_zip_bytes)) as inner_zip:
                xml_names = sorted(n for n in inner_zip.namelist() if n.endswith(".xml"))
                xml_bytes = inner_zip.read(xml_names[-1])
        except Exception:
            continue

        root = ET.fromstring(xml_bytes)

        _NS = "{urn:bvmf.217.01.xsd}"
        trade_date = date
        records = []

        for rpt in root.findall(f".//{_NS}PricRpt"):
            ticker_el = rpt.find(f"{_NS}SctyId/{_NS}TckrSymb")
            if ticker_el is None or not ticker_el.text.startswith("DI1"):
                continue
            ticker = ticker_el.text  # e.g. "DI1F27"
            if len(ticker) != 6:
                continue

            # Extract trade date from first DI1 record found
            if trade_date == date:
                dt_el = rpt.find(f"{_NS}TradDt/{_NS}Dt")
                if dt_el is not None:
                    trade_date = datetime.strptime(dt_el.text, "%Y-%m-%d")

            attribs = rpt.find(f"{_NS}FinInstrmAttrbts")
            if attribs is None:
                continue

            adj_qt = attribs.find(f"{_NS}AdjstdQt")
            prvs_qt = attribs.find(f"{_NS}PrvsAdjstdQt")

            records.append({
                "vencimento": ticker[3:].strip(),  # "F27"
                "AjAntDI1": float(prvs_qt.text) if prvs_qt is not None and prvs_qt.text else None,
                "AjAtualDI1": float(adj_qt.text) if adj_qt is not None and adj_qt.text else None,
            })

        if records:
            return pd.DataFrame(records).reset_index(drop=True), trade_date

    raise RuntimeError("Não foi possível obter dados da B3 nos últimos 5 dias.")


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
    # Values from XML are already numeric floats; just ensure correct dtype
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


def plot_interpolation_curve(df: pd.DataFrame, trade_date: datetime) -> None:
    import os

    output_dir = "./output/di_rates_interpolated"
    os.makedirs(output_dir, exist_ok=True)

    date_str = trade_date.strftime("%Y-%m-%d")
    file_path = f"{output_dir}/di_rates_{date_str}.png"

    if os.path.exists(file_path):
        print(f"Gráfico para {date_str} já existe, pulando.")
        return

    df_clean = df.dropna(subset=['DiasUteisRestantes', 'Taxa']).sort_values('DiasUteisRestantes')
    x, y = df_clean['DiasUteisRestantes'], df_clean['Taxa']
    interp_function = interp1d(x, y, kind='cubic')
    x_new = np.linspace(x.min(), x.max(), num=500)
    y_new = interp_function(x_new)

    plt.figure(figsize=(10, 6))
    plt.plot(x, y, 'o', label='Dados originais')
    plt.plot(x_new, y_new, '-', label='Curva interpolada')
    plt.xlabel('Dias úteis até o vencimento')
    plt.ylabel('Taxa de juros (%)')
    plt.title(f'Curva de Juros DI1 — {date_str}')
    plt.legend()
    plt.grid(True)
    plt.savefig(file_path)
    plt.show()
    print(f"Gráfico salvo em {file_path}")


def main():
    # Main workflow execution
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    holidays = load_holiday_data("./static/feriados_nacionais.xlsx")

    # fetch_b3_di1_data returns the trade date reported by B3 (fixes datetime.today() bug)
    df_di1, trade_date = fetch_b3_di1_data(datetime.today())

    month_dict = {"F": 1, "G": 2, "H": 3, "J": 4, "K": 5, "M": 6, "N": 7, "Q": 8, "U": 9, "V": 10, "X": 11, "Z": 12}
    df_di1 = parse_expiration_date(df_di1, month_dict, holidays)
    df_di1 = calculate_business_days_remaining(df_di1, trade_date, holidays)
    df_di1 = clean_and_convert_data(df_di1)
    df_di1 = calculate_interest_rate(df_di1)

    import os
    os.makedirs("./output/di_rates_data", exist_ok=True)
    date_str = trade_date.strftime("%Y-%m-%d")
    save_to_excel(df_di1, f"./output/di_rates_data/DadosPUsAjustes_DI1_{date_str}.xlsx")
    plot_interpolation_curve(df_di1, trade_date)


if __name__ == "__main__":
    main()

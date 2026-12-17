import pandas as pd
import numpy as np
import os
import re
import warnings
import unicodedata
from datetime import datetime
from database import db_manager
try:
    from psycopg2.extras import execute_values
except ImportError:
    execute_values = None

warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")

def fast_batch_insert(cur, sql_postgres, sql_sqlite, data_tuples, page_size=5000):
    if not data_tuples:
        return
    if db_manager.is_postgres and execute_values:
        execute_values(cur, sql_postgres, data_tuples, page_size=page_size)
    else:
        placeholder = get_param_placeholder()
        sql = sql_sqlite.replace("%s", placeholder)
        for i in range(0, len(data_tuples), page_size):
            cur.executemany(sql, data_tuples[i:i + page_size])


def normalize_col_name(s) -> str:
    """Normaliza o nome de colunas removendo acentos, espaços e caracteres especiais."""
    if not s or pd.isna(s):
        return ""
    n = unicodedata.normalize('NFKD', str(s))
    n = "".join([c for c in n if not unicodedata.combining(c)])
    return n.lower().replace(" ", "").replace("_", "").replace("-", "").replace(".", "")

def auto_read_excel(file_path: str) -> pd.DataFrame:
    """
    Lê um arquivo Excel do ThoughtSpot encontrando a linha de cabeçalho (header) em milissegundos
    e utilizando a engine 'calamine' de alta performance se disponível.
    """
    engine = 'calamine'
    try:
        df_top = pd.read_excel(file_path, nrows=15, header=None, engine=engine)
    except Exception:
        engine = None
        try:
            df_top = pd.read_excel(file_path, nrows=15, header=None)
        except Exception:
            df_top = None

    target_header = 0
    if df_top is not None:
        for h_idx, row in df_top.iterrows():
            named_vals = [val for val in row.values if pd.notna(val) and not str(val).startswith('Unnamed')]
            if len(named_vals) >= 3:
                row_str = ' '.join([normalize_col_name(val) for val in named_vals])
                if any(k in row_str for k in ["personid", "email", "applicants", "certification", "certificacao", "originaljoindate", "startdateforterm"]):
                    target_header = h_idx
                    break

    kwargs = {'engine': engine} if engine else {}
    return pd.read_excel(file_path, header=target_header, **kwargs)




def montar_nome_completo(first, middle, last) -> str:
    """
    Concatena nome, sobrenome e nome do meio limpando espaços extras e aplicando Title Case.
    """
    parts = []
    if pd.notna(first) and str(first).strip() and str(first).strip() != 'nan':
        parts.append(str(first).strip())
    if pd.notna(middle) and str(middle).strip() and str(middle).strip() != 'nan':
        parts.append(str(middle).strip())
    if pd.notna(last) and str(last).strip() and str(last).strip() != 'nan':
        parts.append(str(last).strip())
    
    full_name = " ".join(parts)
    return full_name.title() if full_name else ""

def clean_date(val):
    if pd.isna(val) or str(val).strip() == "" or str(val).strip() == "nan":
        return None
    try:
        dt = pd.to_datetime(val, errors="coerce")
        if pd.isna(dt):
            return None
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return None

def clean_bool(val):
    if pd.isna(val):
        return None
    if isinstance(val, bool):
        return val
    try:
        if isinstance(val, (int, float)):
            if val == 1 or val == 1.0:
                return True
            if val == 0 or val == 0.0:
                return False
    except Exception:
        pass
    
    val_str = str(val).strip().lower()
    if val_str.endswith('.0'):
        val_str = val_str[:-2]
    
    if val_str in ["true", "1", "yes", "sim", "t", "y", "s", "receive", "enabled"]:
        return True
    if val_str in ["false", "0", "no", "não", "nao", "f", "n", "disabled"]:
        return False
    return None

def clean_str(val):
    if pd.isna(val) or str(val).strip() == "" or str(val).strip() == "nan":
        return None
    return str(val).strip()

def clean_int(val):
    if pd.isna(val):
        return None
    try:
        return int(float(val))
    except Exception:
        return None

def clean_float(val):
    if pd.isna(val) or str(val).strip() == "" or str(val).strip() == "nan":
        return None
    try:
        return float(val)
    except Exception:
        return None

def clean_country(val):
    if pd.isna(val) or val is None: 
        return None
    s = str(val).strip().upper()
    if s in ['UNKNOWN', 'BAD RECORD', 'DELETED', '', 'NAN', 'NONE', 'NULL']: 
        return None
    if s in ['BRAZIL', 'BRASIL']: 
        return 'Brasil'
    if s in ['UNITED STATES', 'USA', 'US']: 
        return 'Estados Unidos'
    if s in ['PORTUGAL']: 
        return 'Portugal'
    if s in ['CANADA']: 
        return 'Canadá'
    if s in ['UNITED KINGDOM', 'UK', 'ENGLAND', 'GREAT BRITAIN']: 
        return 'Reino Unido'
    if s in ['SPAIN']: 
        return 'Espanha'
    if s in ['FRANCE']: 
        return 'França'
    if s in ['GERMANY']: 
        return 'Alemanha'
    if s in ['ITALY']: 
        return 'Itália'
    return s.title()

def clean_uf(val, country):
    if pd.isna(val) or val is None: 
        return None
    s = str(val).strip().upper()
    if re.match(r'^\d+$', s): 
        return None
    if s in ['RIO DE JANEIRO', 'ESTADO DO RIO DE JANEIRO']: 
        return 'RJ'
    if s in ['SAO PAULO', 'SÃO PAULO', 'ESTADO DE SAO PAULO']: 
        return 'SP'
    if s in ['MINAS GERAIS']: 
        return 'MG'
    if len(s) == 2 and country == 'Brasil': 
        return s
    if len(s) == 2:
        return s
    return s.title()

def clean_city(val):
    if pd.isna(val) or val is None: 
        return None
    s = str(val).strip()
    s = re.sub(r'[\s,\-]+(RJ|SP|MG|ES|PR|SC|RS|DF|BA|GO|PE|CE|PA|AM|MT|MS|MA|PB|RN|AL|SE|PI|RO|TO|AC|AP|RR)$', '', s, flags=re.IGNORECASE).strip()
    s = re.sub(r'\s+', ' ', s)
    s = s.title()
    fixes = {
        'Rio De Janeiro': 'Rio de Janeiro',
        'Niteroi': 'Niterói',
        'Macae': 'Macaé',
        'Petropolis': 'Petrópolis',
        'Sao Paulo': 'São Paulo',
        'Rio Das Ostras': 'Rio das Ostras',
        'Nova Iguacu': 'Nova Iguaçu',
        'Teresopolis': 'Teresópolis',
        'Brasilia': 'Brasília',
        'Sao Goncalo': 'São Gonçalo',
        'Marica': 'Maricá',
        'Juiz De Fora': 'Juiz de Fora',
        'Volta Redonda': 'Volta Redonda',
        'Campos Dos Goytacazes': 'Campos dos Goytacazes',
        'Cabo Frio': 'Cabo Frio',
        'Angra Dos Reis': 'Angra dos Reis'
    }
    return fixes.get(s, s)

def clean_cep(val):
    if pd.isna(val) or val is None: 
        return None
    digits = re.sub(r'\D', '', str(val).strip())
    if len(digits) == 8 and digits not in ['00000000', '99999999', '11111111']:
        return f'{digits[:5]}-{digits[5:]}'
    s = str(val).strip()
    if s in ['9999999', '00000', '0', 'nan', 'None']: 
        return None
    return s

def clean_address(val):
    if pd.isna(val) or val is None: 
        return None
    s = str(val).strip()
    s = re.sub(r'^[\s,.\-]+|[\s,.\-]+$', '', s)
    s = re.sub(r'\s+', ' ', s)
    return s if s else None

def build_full_address(addr, city, uf, cep, country):
    parts = []
    if addr:
        parts.append(addr)
    if city and uf:
        parts.append(f"{city} - {uf}")
    elif city:
        parts.append(city)
    elif uf:
        parts.append(uf)
    if cep:
        parts.append(cep)
    if country:
        parts.append(country)
    return ", ".join(parts) if parts else None

def approximate_number(n: int) -> int:
    """
    Aproxima o número da residência/edifício para privacidade em mapas:
    - n >= 100: arredonda para a centena (ex: 950 -> 900, 554 -> 500)
    - 10 <= n < 100: arredonda para a dezena (ex: 95 -> 90, 55 -> 50)
    - n < 10: 1
    """
    if n >= 100:
        return (n // 100) * 100
    elif n >= 10:
        return (n // 10) * 10
    else:
        return 1

def clean_address_for_map(addr: str) -> str:
    """
    Higieniza o endereço para gráficos de mapa:
    - Remove complementos hiperdetalhados (apto, bloco, sala, casa, andar, etc.)
    - Arredonda/aproxima o número do logradouro
    - Mantém apenas o nome do logradouro e o número aproximado
    """
    if not addr or not str(addr).strip() or str(addr).strip().lower() in ['nan', 'none']:
        return None
    s = str(addr).strip()
    s = re.sub(r'\s+', ' ', s)
    
    # Formato Internacional/EUA (número no início: '7807 Adagio Ave')
    m_us = re.match(r'^(\d+)\s+([A-Za-zÀ-ÿ\s\.\,\-]+)$', s)
    if m_us:
        num = int(m_us.group(1))
        street = m_us.group(2).strip(', -')
        return f'{approximate_number(num)} {street}'

    # Complemento com barra: 554/302 -> 554
    s = re.sub(r'(\d+)\s*/\s*\d+.*$', r'\1', s, flags=re.IGNORECASE)

    # Padroniza prefixos de número: 'numero 410', 'nº 410', 'n 41'
    s = re.sub(r'\b(n[úu]mero|n[ºo]|no\.|n)\s+(\d+)', r'\2', s, flags=re.IGNORECASE)

    # Remove termos de complemento e tudo o que vier depois
    patterns_cut = [
        r'[\s,\-]+(apto|apt|ap|apartamento|apart|ap\.)\b.*$',
        r'[\s,\-]+(bloco|bl|bl\.)\b.*$',
        r'[\s,\-]+(casa|cs|cs\.)\b.*$',
        r'[\s,\-]+(sala|sl|sl\.)\b.*$',
        r'[\s,\-]+(andar|º\s*andar)\b.*$',
        r'[\s,\-]+(cobertura|cob|cob\.)\b.*$',
        r'[\s,\-]+(fundos|fdes)\b.*$',
        r'[\s,\-]+(lote|lt|quadra|qd)\b.*$',
        r'[\s,\-]+(subsolo)\b.*$'
    ]
    for pat in patterns_cut:
        s = re.sub(pat, '', s, flags=re.IGNORECASE).strip()

    # Formato padrão brasileiro: Logradouro + Número
    m_br = re.search(r'^(.*?)[,\s]+(\d+)\s*(.*?)$', s)
    if m_br:
        street = m_br.group(1).strip(' ,.-')
        num_str = m_br.group(2)
        if len(street) >= 3:
            num = int(num_str)
            return f'{street}, {approximate_number(num)}'

    return s.strip(' ,.-')

def build_map_address(addr_map, city, uf, country):
    """
    Concatena endereço aproximado para mapas com cidade, estado e país (sem expor CEP).
    """
    parts = []
    if addr_map:
        parts.append(addr_map)
    if city and uf:
        parts.append(f"{city} - {uf}")
    elif city:
        parts.append(city)
    elif uf:
        parts.append(uf)
    if country:
        parts.append(country)
    return ", ".join(parts) if parts else None

def get_param_placeholder():
    return "%s" if db_manager.is_postgres else "?"

class ETLPipeline:
    def __init__(self):
        db_manager.init_db()

    def process_members(self, member_files: list[str]) -> dict:
        """
        Processa arquivos de filiados (Histórico e Mês Atual),
        atualizando as tabelas `person`, `membership` e `person_history`.
        """
        placeholder = get_param_placeholder()
        dfs = []
        for file_path in member_files:
            if os.path.exists(file_path):
                df = auto_read_excel(file_path)
                dfs.append(df)

        if not dfs:
            return {"status": "error", "message": "Nenhum arquivo de membros válido fornecido."}

        df_combined = pd.concat(dfs, ignore_index=True)
        
        # Padroniza nomes de colunas de forma ultra flexível
        cols_map = {}
        for col in df_combined.columns:
            c_clean = normalize_col_name(col)
            if "personid" in c_clean or c_clean == "id" or "person" in c_clean or "filiado" in c_clean:
                cols_map[col] = "personid"
            elif "firstname" in c_clean or "primeironome" in c_clean:
                cols_map[col] = "firstname"
            elif "middlename" in c_clean or "nomedomeio" in c_clean:
                cols_map[col] = "middlename"
            elif "lastname" in c_clean or "sobrenome" in c_clean:
                cols_map[col] = "lastname"
            elif "fullname" in c_clean or "nomecompleto" in c_clean:
                cols_map[col] = "fullname"
            elif "primaryemail" in c_clean or "email" in c_clean:
                cols_map[col] = "primaryemail"
            elif "primaryphone" in c_clean or "telefone" in c_clean or "phone" in c_clean:
                cols_map[col] = "primaryphone"
            elif "originaljoindate" in c_clean or "dataprimeirafiliacao" in c_clean or "joindate" in c_clean:
                cols_map[col] = "originaljoindate"
            elif "startdateforterm" in c_clean or "startdate" in c_clean or "inicio" in c_clean:
                cols_map[col] = "startdateforterm"
            elif "enddateforterm" in c_clean or "enddate" in c_clean or "dataexpiracao" in c_clean or "expiracao" in c_clean:
                cols_map[col] = "enddateforterm"
            elif "plannameforchapters" in c_clean or "classificacao" in c_clean or "plan" in c_clean:
                cols_map[col] = "plannameforchapters"
            elif "autorenewstatus" in c_clean or "renovacaoautomatica" in c_clean or "autorenew" in c_clean:
                cols_map[col] = "autorenewstatus"
            elif "issinglemembership" in c_clean or "singlemembership" in c_clean:
                cols_map[col] = "issinglemembership"
            elif any(k in c_clean for k in ["isreceiveelectronicnotifications", "electronicnotifications", "receiveelectronic", "electronicnotification", "notificacoeseletronicas", "notificacaoeletronica", "receiveelectronicnotif"]):
                cols_map[col] = "isreceiveelectronicnotifications"
            elif "industry" in c_clean or "industria" in c_clean:
                cols_map[col] = "industry"
            elif "jobtittle" in c_clean or "jobtitle" in c_clean or "cargo" in c_clean:
                cols_map[col] = "jobtittle"
            elif "primaryaddress" in c_clean or "address" in c_clean or "endereco" in c_clean:
                cols_map[col] = "primaryaddress"
            elif "primaryzip" in c_clean or "zip" in c_clean or "cep" in c_clean:
                cols_map[col] = "primaryzip"
            elif "primarycity" in c_clean or "city" in c_clean or "cidade" in c_clean:
                cols_map[col] = "primarycity"
            elif "tenureinyears" in c_clean or "tenure" in c_clean:
                cols_map[col] = "tenureinyears"
            elif any(k in c_clean for k in ["certificationlist", "certificacoes", "certifications", "certification"]):
                cols_map[col] = "certificationlist"
            elif "primarystate" in c_clean or "state" in c_clean or "estado" in c_clean or c_clean == "uf":
                cols_map[col] = "primarystate"
            elif "primarycountryname" in c_clean or "country" in c_clean or "pais" in c_clean:
                cols_map[col] = "primarycountryname"
            elif "memberdatayearmonth" in c_clean or "mesreferencia" in c_clean:
                cols_map[col] = "memberdatayearmonth"
            elif "iscurrentrenew" in c_clean:
                cols_map[col] = "iscurrentrenew"
            elif "iscurrentexpiration" in c_clean:
                cols_map[col] = "iscurrentexpiration"
            elif "isnonrenew" in c_clean:
                cols_map[col] = "isnonrenew"
            elif c_clean == "isrenew" or "isrenew" in c_clean:
                cols_map[col] = "isrenew"


        df_combined = df_combined.rename(columns=cols_map)
        # Remove colunas duplicadas que tenham sido mapeadas com o mesmo nome
        df_combined = df_combined.loc[:, ~df_combined.columns.duplicated(keep='first')]
        
        # Validação segura da coluna personid
        if 'personid' not in df_combined.columns:
            return {
                "status": "error",
                "message": f"Coluna de identificação ('personid' ou 'Person ID') não foi encontrada no arquivo enviado. Colunas detectadas: {list(df_combined.columns)}"
            }

        # Garante personid válido
        df_combined = df_combined[df_combined['personid'].notna()]
        df_combined['personid'] = df_combined['personid'].astype(int)

        # Trata nome completo (Vetorizado para alta performance)
        if 'fullname' not in df_combined.columns:
            f_col = df_combined['firstname'].fillna('').astype(str).str.strip() if 'firstname' in df_combined.columns else ''
            m_col = df_combined['middlename'].fillna('').astype(str).str.strip() if 'middlename' in df_combined.columns else ''
            l_col = df_combined['lastname'].fillna('').astype(str).str.strip() if 'lastname' in df_combined.columns else ''
            
            combined_names = (f_col + ' ' + m_col + ' ' + l_col).str.replace(r'\s+', ' ', regex=True).str.strip()
            df_combined['fullname'] = combined_names.str.title()

        # Converte para dicionários nativos Python para performance máxima (80k+ registros)
        records = df_combined.to_dict('records')

        persons_inserted = 0
        persons_updated = 0
        history_records_created = 0
        memberships_inserted = 0
        memberships_skipped = 0

        conn = db_manager.get_connection()
        cur = conn.cursor()

        try:
            # 1. Carrega dados de pessoas existentes do banco para comparação
            cur.execute("SELECT personid, primaryemail, primaryphone, primaryaddress FROM person;")
            existing_persons = {}
            for row in cur.fetchall():
                pid, email, phone, addr = row[0], row[1], row[2], row[3]
                existing_persons[pid] = {
                    "email": email or "",
                    "phone": phone or "",
                    "address": addr or ""
                }

            # Prepara lista de pessoas únicas a partir dos registros
            unique_persons = {}
            for row in records:
                pid = clean_int(row.get('personid'))
                if not pid:
                    continue
                email = clean_str(row.get('primaryemail'))
                if email:
                    email = email.lower()
                
                raw_addr = clean_str(row.get('primaryaddress'))
                raw_city = clean_str(row.get('primarycity'))
                raw_state = clean_str(row.get('primarystate'))
                raw_country = clean_str(row.get('primarycountryname'))
                raw_zip = clean_str(row.get('primaryzip'))

                country = clean_country(raw_country)
                if not country and raw_state in ['RJ', 'SP', 'MG', 'DF', 'ES', 'PR', 'SC', 'RS', 'BA']:
                    country = 'Brasil'
                elif not country:
                    country = 'Brasil'

                uf = clean_uf(raw_state, country)
                city = clean_city(raw_city)
                addr = clean_address(raw_addr)
                cep = clean_cep(raw_zip)
                full_addr = build_full_address(addr, city, uf, cep, country)
                addr_map = clean_address_for_map(addr)
                full_addr_map = build_map_address(addr_map, city, uf, country)

                p_data = {
                    "pid": pid,
                    "fullname": clean_str(row.get('fullname')),
                    "email": email,
                    "phone": clean_str(row.get('primaryphone')),
                    "address": addr,
                    "industry": clean_str(row.get('industry')),
                    "jobtittle": clean_str(row.get('jobtittle')),
                    "primaryzip": cep,
                    "primarycity": city,
                    "primarystate": uf,
                    "primarycountryname": country,
                    "primaryaddress_full": full_addr,
                    "primaryaddress_map": addr_map,
                    "primaryaddress_full_map": full_addr_map,
                    "alternativeemail": clean_str(row.get('alternativeemail'))
                }
                unique_persons[pid] = p_data

            # Processa inserção/atualização de pessoas + histórico
            insert_person_sql = f"""
            INSERT INTO person (personid, fullname, primaryemail, primaryphone, primaryaddress, industry, jobtittle, primaryzip, primarycity, primarystate, primarycountryname, primaryaddress_full, primaryaddress_map, primaryaddress_full_map, alternativeemail)
            VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder});
            """

            update_person_sql = f"""
            UPDATE person 
            SET fullname = COALESCE({placeholder}, fullname),
                primaryemail = COALESCE({placeholder}, primaryemail),
                primaryphone = COALESCE({placeholder}, primaryphone),
                primaryaddress = COALESCE({placeholder}, primaryaddress),
                industry = COALESCE({placeholder}, industry),
                jobtittle = COALESCE({placeholder}, jobtittle),
                primaryzip = COALESCE({placeholder}, primaryzip),
                primarycity = COALESCE({placeholder}, primarycity),
                primarystate = COALESCE({placeholder}, primarystate),
                primarycountryname = COALESCE({placeholder}, primarycountryname),
                primaryaddress_full = COALESCE({placeholder}, primaryaddress_full),
                primaryaddress_map = COALESCE({placeholder}, primaryaddress_map),
                primaryaddress_full_map = COALESCE({placeholder}, primaryaddress_full_map),
                alternativeemail = COALESCE({placeholder}, alternativeemail)
            WHERE personid = {placeholder};
            """

            insert_history_sql = f"""
            INSERT INTO person_history (personid, field_changed, old_value, new_value)
            VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder});
            """

            new_persons_batch = []
            history_batch = []
            update_persons_batch = []

            for pid, p in unique_persons.items():
                if pid not in existing_persons:
                    p_tuple = (
                        pid, p["fullname"], p["email"], p["phone"], p["address"],
                        p["industry"], p["jobtittle"], p["primaryzip"], p["primarycity"],
                        p["primarystate"], p["primarycountryname"], p["primaryaddress_full"],
                        p["primaryaddress_map"], p["primaryaddress_full_map"],
                        p["alternativeemail"]
                    )
                    new_persons_batch.append(p_tuple)
                    existing_persons[pid] = {
                        "email": p["email"] or "",
                        "phone": p["phone"] or "",
                        "address": p["address"] or ""
                    }
                else:
                    old_p = existing_persons[pid]
                    changed = False
                    alt_email_to_save = None

                    field_checks = [
                        ("primaryemail", old_p["email"], p["email"]),
                        ("primaryphone", old_p["phone"], p["phone"]),
                        ("primaryaddress", old_p["address"], p["address"])
                    ]

                    for field_name, old_val, new_val in field_checks:
                        if new_val and old_val != new_val:
                            history_batch.append((pid, field_name, old_val, new_val))
                            changed = True
                            if field_name == "primaryemail":
                                alt_email_to_save = old_val

                    if not alt_email_to_save:
                        alt_email_to_save = p["alternativeemail"]

                    if changed:
                        update_persons_batch.append((
                            p["fullname"], p["email"], p["phone"], p["address"],
                            p["industry"], p["jobtittle"], p["primaryzip"], p["primarycity"],
                            p["primarystate"], p["primarycountryname"], p["primaryaddress_full"],
                            p["primaryaddress_map"], p["primaryaddress_full_map"],
                            alt_email_to_save, pid
                        ))
                        existing_persons[pid] = {
                            "email": p["email"] if p["email"] else old_p["email"],
                            "phone": p["phone"] if p["phone"] else old_p["phone"],
                            "address": p["address"] if p["address"] else old_p["address"]
                        }

            # Executa inserções e atualizações em lote de alta performance (fast_batch_insert)
            if new_persons_batch:
                person_pg = "INSERT INTO person (personid, fullname, primaryemail, primaryphone, primaryaddress, industry, jobtittle, primaryzip, primarycity, primarystate, primarycountryname, primaryaddress_full, primaryaddress_map, primaryaddress_full_map, alternativeemail) VALUES %s ON CONFLICT (personid) DO NOTHING;"
                person_sqlite = "INSERT INTO person (personid, fullname, primaryemail, primaryphone, primaryaddress, industry, jobtittle, primaryzip, primarycity, primarystate, primarycountryname, primaryaddress_full, primaryaddress_map, primaryaddress_full_map, alternativeemail) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (personid) DO NOTHING;"
                fast_batch_insert(cur, person_pg, person_sqlite, new_persons_batch, page_size=5000)
                persons_inserted = len(new_persons_batch)

            if history_batch:
                hist_pg = "INSERT INTO person_history (personid, field_changed, old_value, new_value) VALUES %s;"
                hist_sqlite = "INSERT INTO person_history (personid, field_changed, old_value, new_value) VALUES (%s, %s, %s, %s);"
                fast_batch_insert(cur, hist_pg, hist_sqlite, history_batch, page_size=5000)
                history_records_created = len(history_batch)

            if update_persons_batch:
                batch_size = 1000
                for i in range(0, len(update_persons_batch), batch_size):
                    cur.executemany(update_person_sql, update_persons_batch[i:i + batch_size])
                persons_updated = len(update_persons_batch)

            # 2. Processa tabela MEMBERSHIP em lote (Incremental por personid + startdateforterm)
            cur.execute("SELECT membership_id, personid, startdateforterm, plannameforchapters FROM membership WHERE startdateforterm IS NOT NULL;")
            existing_memberships = {}
            for row in cur.fetchall():
                m_id, pid, sdt, plan = row[0], row[1], str(row[2]), row[3]
                existing_memberships[(pid, sdt)] = {"membership_id": m_id, "plannameforchapters": plan}

            new_memberships_batch = []
            update_plans_batch = []

            # Prioriza linhas com plano preenchido
            records.sort(key=lambda r: 0 if (clean_str(r.get('plannameforchapters')) or '') != '' else 1)

            for row in records:
                pid = clean_int(row.get('personid'))
                if not pid:
                    continue
                
                orig_dt_str = clean_date(row.get('originaljoindate'))
                start_dt_str = clean_date(row.get('startdateforterm'))
                end_dt_str = clean_date(row.get('enddateforterm'))
                plan_name = clean_str(row.get('plannameforchapters'))
                
                m_key = (pid, str(start_dt_str)) if start_dt_str else None

                if m_key and m_key in existing_memberships:
                    existing_entry = existing_memberships[m_key]
                    # Se o registro existente no banco estava sem plano e a nova linha traz o plano, enfileira UPDATE
                    if plan_name and (not existing_entry.get('plannameforchapters') or str(existing_entry.get('plannameforchapters')).strip() == ''):
                        update_plans_batch.append((plan_name, existing_entry['membership_id']))
                        existing_entry['plannameforchapters'] = plan_name
                    memberships_skipped += 1
                    continue

                # Trata tenureinyears: se não vier preenchido no Excel, calcula com base em startdateforterm e originaljoindate
                tenure_val = clean_float(row.get('tenureinyears'))
                if tenure_val is None:
                    try:
                        d_orig = pd.to_datetime(orig_dt_str) if orig_dt_str else None
                        d_start = pd.to_datetime(start_dt_str) if start_dt_str else None
                        d_end = pd.to_datetime(end_dt_str) if end_dt_str else None
                        
                        if d_start and d_orig and d_start >= d_orig:
                            days_diff = (d_start - d_orig).days
                            tenure_val = round(days_diff / 365.25, 2)
                        elif d_end and d_orig and d_end >= d_orig:
                            days_diff = (d_end - d_orig).days
                            tenure_val = round(days_diff / 365.25, 2)
                        elif d_orig:
                            days_diff = (datetime.now() - d_orig).days
                            tenure_val = round(days_diff / 365.25, 2)
                    except Exception:
                        tenure_val = None

                m_tuple = (
                    pid,
                    orig_dt_str,
                    start_dt_str,
                    end_dt_str,
                    plan_name,
                    clean_str(row.get('autorenewstatus')),
                    clean_bool(row.get('issinglemembership')),
                    clean_bool(row.get('isreceiveelectronicnotifications')),
                    tenure_val
                )
                new_memberships_batch.append(m_tuple)

                if m_key:
                    existing_memberships[m_key] = {"membership_id": None, "plannameforchapters": plan_name}

            if update_plans_batch:
                cur.executemany("UPDATE membership SET plannameforchapters = %s WHERE membership_id = %s;", update_plans_batch)

            if new_memberships_batch:
                memb_pg = "INSERT INTO membership (personid, originaljoindate, startdateforterm, enddateforterm, plannameforchapters, autorenewstatus, issinglemembership, isreceiveelectronicnotifications, tenureinyears) VALUES %s;"
                memb_sqlite = "INSERT INTO membership (personid, originaljoindate, startdateforterm, enddateforterm, plannameforchapters, autorenewstatus, issinglemembership, isreceiveelectronicnotifications, tenureinyears) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s);"
                fast_batch_insert(cur, memb_pg, memb_sqlite, new_memberships_batch, page_size=5000)
                memberships_inserted = len(new_memberships_batch)

            # 3. Processa status mensal oficial do ThoughtSpot (member_monthly_status)
            monthly_status_batch = []
            seen_monthly = set()
            for row in records:
                pid = clean_int(row.get('personid'))
                m_month = clean_date(row.get('memberdatayearmonth'))
                if not pid or not m_month:
                    continue
                
                key_monthly = (pid, m_month)
                if key_monthly in seen_monthly:
                    continue
                seen_monthly.add(key_monthly)

                renew = clean_bool(row.get('iscurrentrenew'))
                expir = clean_bool(row.get('iscurrentexpiration'))
                is_renew = clean_bool(row.get('isrenew'))
                is_nonrenew = clean_bool(row.get('isnonrenew'))

                if any(v is not None for v in [renew, expir, is_renew, is_nonrenew]):
                    monthly_status_batch.append((
                        pid, m_month, renew, expir, is_renew, is_nonrenew
                    ))

            monthly_status_upserted = 0
            if monthly_status_batch:
                ms_pg = """
                INSERT INTO member_monthly_status (
                    personid, memberdatayearmonth, iscurrentrenew, iscurrentexpiration, isrenew, isnonrenew
                ) VALUES %s
                ON CONFLICT (personid, memberdatayearmonth) DO UPDATE SET
                    iscurrentrenew = COALESCE(EXCLUDED.iscurrentrenew, member_monthly_status.iscurrentrenew),
                    iscurrentexpiration = COALESCE(EXCLUDED.iscurrentexpiration, member_monthly_status.iscurrentexpiration),
                    isrenew = COALESCE(EXCLUDED.isrenew, member_monthly_status.isrenew),
                    isnonrenew = COALESCE(EXCLUDED.isnonrenew, member_monthly_status.isnonrenew);
                """
                ms_sqlite = """
                INSERT INTO member_monthly_status (
                    personid, memberdatayearmonth, iscurrentrenew, iscurrentexpiration, isrenew, isnonrenew
                ) VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (personid, memberdatayearmonth) DO UPDATE SET
                    iscurrentrenew = COALESCE(excluded.iscurrentrenew, member_monthly_status.iscurrentrenew),
                    iscurrentexpiration = COALESCE(excluded.iscurrentexpiration, member_monthly_status.iscurrentexpiration),
                    isrenew = COALESCE(excluded.isrenew, member_monthly_status.isrenew),
                    isnonrenew = COALESCE(excluded.isnonrenew, member_monthly_status.isnonrenew);
                """
                fast_batch_insert(cur, ms_pg, ms_sqlite, monthly_status_batch, page_size=5000)
                monthly_status_upserted = len(monthly_status_batch)

            conn.commit()

            return {
                "status": "success",
                "persons_inserted": persons_inserted,
                "persons_updated": persons_updated,
                "history_records_created": history_records_created,
                "memberships_inserted": memberships_inserted,
                "memberships_skipped": memberships_skipped,
                "memberships_plans_updated": len(update_plans_batch),
                "monthly_status_upserted": monthly_status_upserted
            }


        except Exception as e:
            conn.rollback()
            return {"status": "error", "message": str(e)}
        finally:
            conn.close()

    def process_certifications(self, cert_files: list[str]) -> dict:
        """
        Processa planilhas de certificações, atualizando `person` e `certification`.
        """
        placeholder = get_param_placeholder()
        dfs = []
        for file_path in cert_files:
            if os.path.exists(file_path):
                df = auto_read_excel(file_path)
                dfs.append(df)

        if not dfs:
            return {"status": "error", "message": "Nenhum arquivo de certificação fornecido."}

        df_combined = pd.concat(dfs, ignore_index=True)
        
        # Mapeamento de colunas ultra flexível
        cols_map = {}
        for col in df_combined.columns:
            c_clean = normalize_col_name(col)
            if "personid" in c_clean or c_clean == "id" or "person" in c_clean or "filiado" in c_clean or "memberid" in c_clean:
                cols_map[col] = "personid"
            elif "certificationid" in c_clean or "idcertificacao" in c_clean or "certificacaoid" in c_clean:
                cols_map[col] = "certificationid"
            elif any(k in c_clean for k in ["certificationtypename", "certificacao", "type", "nomecertificacao", "tipocertificacao"]):
                cols_map[col] = "certificationtypename"
            elif any(k in c_clean for k in ["originalgrantdate", "grantdate", "dataconcessao", "concessao", "dataoutorga", "outorga", "dategranted"]):
                cols_map[col] = "originalgrantdate"
            elif any(k in c_clean for k in ["effectivestartdate", "startdate", "datainicio", "inicio"]):
                cols_map[col] = "effectivestartdate"
            elif any(k in c_clean for k in ["effectiveenddate", "enddate", "dataexpiracao", "expiracao", "datafim", "fim"]):
                cols_map[col] = "effectiveenddate"
            elif any(k in c_clean for k in ["certificationstatusname", "statuscertificacao", "status"]):
                cols_map[col] = "certificationstatusname"
            elif any(k in c_clean for k in ["totalcycleseqno", "cycleseqno", "qtdeciclos", "ciclos"]):
                cols_map[col] = "total_cycleseqno"
            elif "firstname" in c_clean or "primeironome" in c_clean:
                cols_map[col] = "firstname"
            elif "middlename" in c_clean or "nomedomeio" in c_clean:
                cols_map[col] = "middlename"
            elif "lastname" in c_clean or "sobrenome" in c_clean:
                cols_map[col] = "lastname"
            elif "fullname" in c_clean or "nomecompleto" in c_clean:
                cols_map[col] = "fullname"
            elif "primaryemail" in c_clean or "email" in c_clean:
                cols_map[col] = "primaryemail"
            elif "primaryphone" in c_clean or "phone" in c_clean or "telefone" in c_clean:
                cols_map[col] = "primaryphone"

        df_combined = df_combined.rename(columns=cols_map)
        df_combined = df_combined.loc[:, ~df_combined.columns.duplicated(keep='first')]

        if 'personid' not in df_combined.columns:
            return {
                "status": "error",
                "message": f"Coluna de identificação ('personid' ou 'Person ID') não foi encontrada no arquivo de certificações. Colunas detectadas: {list(df_combined.columns)}"
            }

        df_combined = df_combined[df_combined['personid'].notna()]
        df_combined['personid'] = df_combined['personid'].astype(int)

        # Garante nome completo
        if 'fullname' not in df_combined.columns:
            f_name = df_combined['firstname'] if 'firstname' in df_combined.columns else pd.Series()
            m_name = df_combined['middlename'] if 'middlename' in df_combined.columns else pd.Series()
            l_name = df_combined['lastname'] if 'lastname' in df_combined.columns else pd.Series()
            
            names = []
            for i in range(len(df_combined)):
                first = f_name.iloc[i] if not f_name.empty else ""
                mid = m_name.iloc[i] if not m_name.empty else ""
                last = l_name.iloc[i] if not l_name.empty else ""
                names.append(montar_nome_completo(first, mid, last))
            df_combined['fullname'] = names

        certs_inserted = 0
        conn = db_manager.get_connection()
        cur = conn.cursor()

        try:
            # Upsert na tabela PERSON em lote para garantir foreign key
            person_sql_pg = "INSERT INTO person (personid, fullname, primaryemail, primaryphone) VALUES %s ON CONFLICT (personid) DO UPDATE SET fullname = COALESCE(person.fullname, EXCLUDED.fullname), primaryemail = COALESCE(person.primaryemail, EXCLUDED.primaryemail), primaryphone = COALESCE(person.primaryphone, EXCLUDED.primaryphone);"
            person_sql_sqlite = "INSERT INTO person (personid, fullname, primaryemail, primaryphone) VALUES (%s, %s, %s, %s) ON CONFLICT (personid) DO UPDATE SET fullname = COALESCE(person.fullname, excluded.fullname), primaryemail = COALESCE(person.primaryemail, excluded.primaryemail), primaryphone = COALESCE(person.primaryphone, excluded.primaryphone);"

            unique_person_tuples = {}
            for idx, row in df_combined.iterrows():
                pid = clean_int(row['personid'])
                if not pid or pid in unique_person_tuples:
                    continue
                email = clean_str(row.get('primaryemail'))
                if email:
                    email = email.lower()
                unique_person_tuples[pid] = (pid, clean_str(row.get('fullname')), email, clean_str(row.get('primaryphone')))

            person_tuples = list(unique_person_tuples.values())
            if person_tuples:
                fast_batch_insert(cur, person_sql_pg, person_sql_sqlite, person_tuples, page_size=5000)


            # Inserção incremental na tabela CERTIFICATION (Deduplicação por personid + certificationtypename + effectivestartdate)
            cur.execute("SELECT personid, certificationtypename, effectivestartdate FROM certification;")
            existing_certs = set(
                (clean_int(r[0]), clean_str(r[1]).strip().upper() if r[1] else "", str(clean_date(r[2]))) for r in cur.fetchall()
            )
            
            sql_pg = "INSERT INTO certification (certificationid, personid, certificationtypename, originalgrantdate, effectivestartdate, effectiveenddate, certificationstatusname, total_cycleseqno) VALUES %s ON CONFLICT (certificationid) DO NOTHING;"
            sql_sqlite = "INSERT INTO certification (certificationid, personid, certificationtypename, originalgrantdate, effectivestartdate, effectiveenddate, certificationstatusname, total_cycleseqno) VALUES (%s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (certificationid) DO NOTHING;"

            new_certs_batch = []
            certs_skipped = 0

            for row in df_combined.to_dict('records'):
                pid = clean_int(row.get('personid'))
                if not pid:
                    continue

                ctype = clean_str(row.get('certificationtypename'))
                if not ctype:
                    continue

                c_status = clean_str(row.get('certificationstatusname'))
                if not c_status or c_status.strip().title() not in ['Certified', 'Expired', 'Suspended']:
                    certs_skipped += 1
                    continue
                c_status = c_status.strip().title()

                start_dt = clean_date(row.get('effectivestartdate')) or clean_date(row.get('originalgrantdate'))
                grant_dt = clean_date(row.get('originalgrantdate')) or start_dt or datetime.now().strftime("%Y-%m-%d")
                if not start_dt:
                    start_dt = grant_dt

                c_key = (pid, ctype.strip().upper(), str(start_dt))

                if c_key in existing_certs:
                    certs_skipped += 1
                    continue

                cid = clean_int(row.get('certificationid'))
                if not cid:
                    # Auto-gera ID determinístico baseado na chave única
                    cid = abs(hash(f"{pid}_{ctype.strip().upper()}_{start_dt}")) % (10**12)

                c_tuple = (
                    cid,
                    pid,
                    ctype,
                    grant_dt,
                    start_dt,
                    clean_date(row.get('effectiveenddate')),
                    c_status,
                    clean_int(row.get('total_cycleseqno'))
                )
                new_certs_batch.append(c_tuple)
                existing_certs.add(c_key)



            if new_certs_batch:
                fast_batch_insert(cur, sql_pg, sql_sqlite, new_certs_batch, page_size=5000)
                certs_inserted = len(new_certs_batch)


            conn.commit()

            return {
                "status": "success",
                "certifications_inserted": certs_inserted,
                "certifications_skipped": certs_skipped
            }

        except Exception as e:
            conn.rollback()
            return {"status": "error", "message": str(e)}
        finally:
            conn.close()

    def process_volunteers(self, vol_file: str) -> dict:
        """
        Processa a planilha Voluntarios.xlsx com a regra de negócio do notebook (célula 103):
        - Ordena por data de início descendente
        - Filtra e-mails únicos (exclui duplicados)
        - Exclui candidaturas com status 'Complete'
        """
        placeholder = get_param_placeholder()
        if not os.path.exists(vol_file):
            return {"status": "error", "message": f"Arquivo {vol_file} não encontrado."}

        df = auto_read_excel(vol_file)

        # Mapeamento de colunas
        cols_map = {}
        for col in df.columns:
            c_low = col.lower()
            if "personid" in c_low or "id" == c_low:
                cols_map[col] = "personid"
            elif "applicants" in c_low or "nome" in c_low or "applicant" in c_low:
                cols_map[col] = "applicants"
            elif "opportunity name" in c_low or "oportunidade" in c_low:
                cols_map[col] = "opportunity_name"
            elif "opportunity description" in c_low or "descricao" in c_low:
                cols_map[col] = "opportunity_description"
            elif "application status" in c_low or "status" in c_low:
                cols_map[col] = "application_status"
            elif "email address" in c_low or "email" in c_low:
                cols_map[col] = "email_address"
            elif "start date" in c_low:
                cols_map[col] = "application_service_start_date"
            elif "end date" in c_low:
                cols_map[col] = "application_service_end_date"
            elif "phone" in c_low or "telefone" in c_low:
                cols_map[col] = "primaryphone"
            elif "address" in c_low or "endereco" in c_low:
                cols_map[col] = "primaryaddress"
            elif "city" in c_low or "cidade" in c_low:
                cols_map[col] = "primarycity"
            elif "zip" in c_low or "cep" in c_low:
                cols_map[col] = "primaryzip"

        df = df.rename(columns=cols_map)

        # 1) Filtrar status: manter apenas candidaturas ativas (excluir status 'Complete' / histórico encerrado)
        if 'application_status' in df.columns:
            df = df[df['application_status'].astype(str).str.strip().str.lower() != 'complete']

        # 2) Converter datas para datetime e ordenar da mais nova para a mais antiga
        if 'application_service_start_date' in df.columns:
            df['application_service_start_date'] = pd.to_datetime(df['application_service_start_date'], errors='coerce')
            df = df.sort_values(by='application_service_start_date', ascending=False).reset_index(drop=True)

        if 'application_service_end_date' in df.columns:
            df['application_service_end_date'] = pd.to_datetime(df['application_service_end_date'], errors='coerce')

        # 3) Email minúsculo e limpo
        if 'email_address' in df.columns:
            df['email_address'] = df['email_address'].astype(str).str.lower().str.strip()
        
        # 4) Deduplicar eventuais registros idênticos da mesma pessoa na mesma oportunidade
        subset_cols = [c for c in ['personid', 'opportunity_name'] if c in df.columns]
        if subset_cols:
            df = df.drop_duplicates(subset=subset_cols, keep='first')

        vols_inserted = 0
        persons_inserted = 0
        conn = db_manager.get_connection()
        cur = conn.cursor()

        try:
            # 1. Upsert na tabela PERSON em lote para garantir foreign key
            person_sql_pg = """
            INSERT INTO person (personid, fullname, primaryemail, primaryphone) 
            VALUES %s 
            ON CONFLICT (personid) DO UPDATE SET 
                fullname = COALESCE(person.fullname, EXCLUDED.fullname),
                primaryemail = COALESCE(person.primaryemail, EXCLUDED.primaryemail),
                primaryphone = COALESCE(person.primaryphone, EXCLUDED.primaryphone);
            """
            person_sql_sqlite = """
            INSERT INTO person (personid, fullname, primaryemail, primaryphone) 
            VALUES (%s, %s, %s, %s) 
            ON CONFLICT (personid) DO UPDATE SET 
                fullname = COALESCE(person.fullname, excluded.fullname),
                primaryemail = COALESCE(person.primaryemail, excluded.primaryemail),
                primaryphone = COALESCE(person.primaryphone, excluded.primaryphone);
            """

            unique_person_tuples = {}
            for idx, row in df.iterrows():
                pid = clean_int(row.get('personid'))
                if not pid or pid in unique_person_tuples:
                    continue
                email = clean_str(row.get('email_address')) or clean_str(row.get('primaryemail'))
                if email:
                    email = email.lower()
                name = clean_str(row.get('applicants')) or clean_str(row.get('fullname'))
                phone = clean_str(row.get('primaryphone')) or clean_str(row.get('phone'))
                unique_person_tuples[pid] = (pid, name, email, phone)

            person_tuples = list(unique_person_tuples.values())
            if person_tuples:
                fast_batch_insert(cur, person_sql_pg, person_sql_sqlite, person_tuples, page_size=5000)
                persons_inserted = len(person_tuples)

            # 2. Carregar informações de Termo de Voluntariado (Auditoria do RH) se disponível
            termo_map = {}
            possible_rh_files = [
                os.path.join(os.path.dirname(vol_file), 'planilha atualizada pmi.xlsx'),
                'planilhas/planilha atualizada pmi.xlsx'
            ]
            for rh_f in possible_rh_files:
                if os.path.exists(rh_f):
                    try:
                        import openpyxl
                        wb_rh = openpyxl.load_workbook(rh_f, data_only=True)
                        if 'Nas duas bases' in wb_rh.sheetnames:
                            df_a = pd.DataFrame(wb_rh['Nas duas bases'].values)
                            df_a.columns = df_a.iloc[0]
                            df_a = df_a.iloc[1:]
                            for _, r_a in df_a.iterrows():
                                try:
                                    p_id = int(float(r_a['ID PMI / Person Id']))
                                    st_val = str(r_a['Status do termo']).strip()
                                    termo_map[p_id] = (st_val, st_val == 'Assinado')
                                except:
                                    pass
                        if 'Somente na base' in wb_rh.sheetnames:
                            df_b = pd.DataFrame(wb_rh['Somente na base'].values)
                            df_b.columns = df_b.iloc[0]
                            df_b = df_b.iloc[1:]
                            for _, r_b in df_b.iterrows():
                                possivel = str(r_b.get('Possível cadastro nos ativos') or '')
                                if '—' in possivel:
                                    try:
                                        p_id = int(possivel.split('—')[0].strip())
                                        st_val = str(r_b['Status do termo']).strip()
                                        termo_map[p_id] = (st_val, st_val == 'Assinado')
                                    except:
                                        pass
                        break
                    except Exception as e_rh:
                        print(f"Aviso ao carregar termo do RH: {e_rh}")

            cur.execute("DELETE FROM voluntary;")

            vol_pg = "INSERT INTO voluntary (personid, applicants, opportunity_name, application_status, opportunity_description, email_address, application_service_start_date, application_service_end_date, termo_assinado, termo_status) VALUES %s;"
            vol_sqlite = "INSERT INTO voluntary (personid, applicants, opportunity_name, application_status, opportunity_description, email_address, application_service_start_date, application_service_end_date, termo_assinado, termo_status) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);"

            vol_tuples = []
            for idx, row in df.iterrows():
                pid = clean_int(row.get('personid'))
                if not pid:
                    continue
                start_dt = clean_date(row.get('application_service_start_date'))
                end_dt = clean_date(row.get('application_service_end_date'))
                t_status, t_signed = termo_map.get(pid, ('Não Consta', False))
                
                v_tuple = (
                    pid,
                    clean_str(row.get('applicants')),
                    clean_str(row.get('opportunity_name')),
                    clean_str(row.get('application_status')),
                    clean_str(row.get('opportunity_description')),
                    clean_str(row.get('email_address')),
                    start_dt,
                    end_dt,
                    t_signed,
                    t_status
                )
                vol_tuples.append(v_tuple)

            if vol_tuples:
                fast_batch_insert(cur, vol_pg, vol_sqlite, vol_tuples, page_size=5000)
                vols_inserted = len(vol_tuples)

            conn.commit()

            return {
                "status": "success", 
                "volunteers_inserted": vols_inserted,
                "persons_processed": persons_inserted
            }
        except Exception as e:
            conn.rollback()
            return {"status": "error", "message": str(e)}
        finally:
            conn.close()

    def process_payments(self, payment_file: str) -> dict:
        """
        Processa a planilha PAYMENT_WORKSHEET.xlsx (atualização trimestral)
        e realiza upsert na tabela chapter_payment.
        """
        if not os.path.exists(payment_file):
            return {"status": "error", "message": f"Arquivo {payment_file} não encontrado."}

        df = auto_read_excel(payment_file)

        cols_map = {}
        for col in df.columns:
            c_norm = normalize_col_name(col)
            if c_norm in ("personid", "id"):
                cols_map[col] = "personid"
            elif c_norm == "couponcode":
                cols_map[col] = "coupon_code"
            elif c_norm == "chapterpaymentstatus":
                cols_map[col] = "chapter_payment_status"
            elif c_norm == "monthlychapterpaymentdate":
                cols_map[col] = "monthly_chapter_payment_date"
            elif c_norm == "monthlycustomerorderdate":
                cols_map[col] = "monthly_customer_order_date"
            elif c_norm == "salesinvoiceid":
                cols_map[col] = "sales_invoice_id"
            elif c_norm == "customerordernumber":
                cols_map[col] = "customer_order_number"
            elif c_norm == "totalamount":
                cols_map[col] = "total_amount"

        df = df.rename(columns=cols_map)

        required_cols = {"personid", "sales_invoice_id", "customer_order_number"}
        missing = required_cols - set(df.columns)
        if missing:
            return {
                "status": "error",
                "message": f"Colunas obrigatórias ausentes na planilha de pagamentos: {', '.join(sorted(missing))}"
            }

        payment_tuples_map = {}
        for _, row in df.iterrows():
            pid = clean_int(row.get("personid"))
            invoice_id = clean_str(row.get("sales_invoice_id"))
            order_num = clean_str(row.get("customer_order_number"))
            if not pid or not invoice_id or not order_num:
                continue

            key = (pid, invoice_id, order_num)
            payment_tuples_map[key] = (
                pid,
                clean_str(row.get("coupon_code")),
                clean_str(row.get("chapter_payment_status")),
                clean_date(row.get("monthly_chapter_payment_date")),
                clean_date(row.get("monthly_customer_order_date")),
                invoice_id,
                order_num,
                clean_float(row.get("total_amount"))
            )

        payment_tuples = list(payment_tuples_map.values())
        if not payment_tuples:
            return {"status": "error", "message": "Nenhum registro válido encontrado na planilha de pagamentos."}

        conn = db_manager.get_connection()
        cur = conn.cursor()
        try:
            sql_pg = """
            INSERT INTO chapter_payment (
                personid, coupon_code, chapter_payment_status,
                monthly_chapter_payment_date, monthly_customer_order_date,
                sales_invoice_id, customer_order_number, total_amount
            )
            VALUES %s
            ON CONFLICT (personid, sales_invoice_id, customer_order_number) DO UPDATE SET
                coupon_code = EXCLUDED.coupon_code,
                chapter_payment_status = EXCLUDED.chapter_payment_status,
                monthly_chapter_payment_date = EXCLUDED.monthly_chapter_payment_date,
                monthly_customer_order_date = EXCLUDED.monthly_customer_order_date,
                total_amount = EXCLUDED.total_amount,
                updated_at = CURRENT_TIMESTAMP;
            """
            sql_sqlite = """
            INSERT INTO chapter_payment (
                personid, coupon_code, chapter_payment_status,
                monthly_chapter_payment_date, monthly_customer_order_date,
                sales_invoice_id, customer_order_number, total_amount
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (personid, sales_invoice_id, customer_order_number) DO UPDATE SET
                coupon_code = excluded.coupon_code,
                chapter_payment_status = excluded.chapter_payment_status,
                monthly_chapter_payment_date = excluded.monthly_chapter_payment_date,
                monthly_customer_order_date = excluded.monthly_customer_order_date,
                total_amount = excluded.total_amount,
                updated_at = CURRENT_TIMESTAMP;
            """
            fast_batch_insert(cur, sql_pg, sql_sqlite, payment_tuples, page_size=1000)
            conn.commit()
            return {
                "status": "success",
                "payments_processed": len(payment_tuples)
            }
        except Exception as e:
            conn.rollback()
            return {"status": "error", "message": str(e)}
        finally:
            conn.close()

pipeline = ETLPipeline()

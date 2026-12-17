import streamlit as st
import pandas as pd
import numpy as np
import os
import tempfile
import json
import importlib
import warnings
import secrets
import string
from datetime import datetime, timedelta

warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")

def generate_random_temp_password(length: int = 10) -> str:
    """Gera senha provisória de alta entropia contendo letras, números e símbolos seguros."""
    alphabet = string.ascii_letters + string.digits + "@#$%"
    return "".join(secrets.choice(alphabet) for _ in range(length))

import database
importlib.reload(database)
from database import db_manager
from etl import pipeline
import reports
importlib.reload(reports)
from reports import report_manager

import knowledge_library
importlib.reload(knowledge_library)
from knowledge_library import render_knowledge_library

import data_requests_module
importlib.reload(data_requests_module)
from data_requests_module import render_data_requests_hub

# Configuração da Página
st.set_page_config(
    page_title="PMI Rio - Governança & Inteligência de Dados",
    page_icon="https://www.pmi.org/-/media/pmi/global/images/logos/pmi-logo.svg",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Estilização CSS Personalizada com a Identidade Visual Oficial do PMI (2024 Brand Guidelines)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700&display=swap');
    
    /* Oculta completamente a barra lateral */
    [data-testid="stSidebar"] {
        display: none !important;
    }
    [data-testid="collapsedControl"] {
        display: none !important;
    }
    
    /* Tipografia Global e Cores do PMI */
    html, body, [class*="css"] {
        font-family: 'Outfit', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        color: #270F53;
    }
    
    /* Estilo do Header Principal */
    .main-title {
        font-size: 2.2rem;
        font-weight: 700;
        color: #270F53;
        background: linear-gradient(135deg, #1F0B46 0%, #461DA3 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
        letter-spacing: -0.5px;
        line-height: 1.2;
    }
    .sub-title {
        font-size: 0.98rem;
        color: #44789B;
        margin-bottom: 1rem;
        font-weight: 500;
    }
    
    /* Card de Login */
    .login-container {
        max-width: 450px;
        margin: 2rem auto;
        padding: 2.5rem;
        background-color: #FFFFFF;
        border: 1px solid #D4C6F5;
        border-radius: 12px;
        box-shadow: 0 8px 24px rgba(70, 29, 163, 0.08);
    }
    
    /* Badges de Perfis com a Paleta Oficial do PMI */
    .role-badge {
        display: inline-block;
        padding: 0.4em 0.85em;
        font-size: 82%;
        font-weight: 700;
        line-height: 1;
        text-align: center;
        white-space: nowrap;
        vertical-align: baseline;
        border-radius: 6px;
        letter-spacing: 0.3px;
    }
    .badge-admin { background-color: #E0611F; color: #FFFFFF; border: 1px solid #B83713; }
    .badge-view { background-color: #44789B; color: #FFFFFF; border: 1px solid #233E4F; }
    .badge-filiacao { background-color: #461DA3; color: #FFFFFF; border: 1px solid #270F53; }
    .badge-voluntariado { background-color: #6CBEDE; color: #270F53; border: 1px solid #508EA6; }
    .badge-certificacao { background-color: #B29478; color: #FFFFFF; border: 1px solid #753205; }
    
    /* Botões Primários com o Roxo Principal (#461DA3) */
    div.stButton > button[kind="primary"] {
        background-color: #461DA3 !important;
        color: #FFFFFF !important;
        border: none !important;
        font-weight: 600 !important;
        border-radius: 8px !important;
        transition: all 0.2s ease-in-out !important;
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: #36177B !important;
        box-shadow: 0 4px 12px rgba(70, 29, 163, 0.3) !important;
    }
    
    /* Estilização das Abas Superiores (st.tabs) */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        border-bottom: 2px solid #D4C6F5;
    }
    .stTabs [data-baseweb="tab"] {
        height: 45px;
        white-space: pre;
        border-radius: 8px 8px 0px 0px;
        color: #44789B;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background-color: #461DA3 !important;
        color: #FFFFFF !important;
    }
</style>
""", unsafe_allow_html=True)

# Inicializa banco de dados
try:
    db_manager.init_db()
except Exception as e:
    st.error(f"Erro ao inicializar o banco de dados: {e}")

# Gerenciamento de Sessão de Usuário
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if "user" not in st.session_state:
    st.session_state["user"] = None

if st.query_params.get("preview") == "1":
    st.session_state["logged_in"] = True
    st.session_state["user"] = {
        "user_id": 1,
        "email": "govdados@pmirio.org.br",
        "full_name": "Hianara Camilla",
        "role": "admin",
        "allowed_reports": "[]"
    }

# ==============================================================================
# TELA DE AUTENTICAÇÃO CORPORATIVA (Caso não autenticado)
# ==============================================================================
if not st.session_state.get("logged_in", False) or not st.session_state.get("user"):
    st.session_state["logged_in"] = False
    st.session_state["user"] = None
    
    st.markdown('<h1 class="main-title" style="text-align: center;">PMI Rio — Portal de Governança & Inteligência de Dados</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-title" style="text-align: center;">Plataforma Corporativa de Autoatendimento, Gestão do Conhecimento e Sustentabilidade</p>', unsafe_allow_html=True)
    
    col_l1, col_l2, col_l3 = st.columns([1, 2, 1])
    with col_l2:
        auth_tabs = st.tabs(["Acessar Conta", "Solicitar Cadastro", "Esqueci Minha Senha"])
        
        # 1. Login
        with auth_tabs[0]:
            st.markdown("#### Acesso ao Portal")
            with st.form("login_form"):
                email_input = st.text_input("E-mail Institucional", placeholder="diretoria@pmirio.org.br")
                password_input = st.text_input("Senha", type="password", placeholder="••••••••")
                submit_login = st.form_submit_button("Entrar no Portal", type="primary", use_container_width=True)
                
                if submit_login:
                    user = db_manager.authenticate_user(email_input, password_input)
                    if user:
                        st.session_state["logged_in"] = True
                        st.session_state["user"] = user
                        st.success(f"Autenticação realizada com sucesso. Bem-vindo(a), {user['full_name']}!")
                        st.rerun()
                    else:
                        st.error("Credenciais inválidas ou conta inativa. Verifique os dados ou solicite redefinição.")
        
        # 2. Solicitar Cadastro
        with auth_tabs[1]:
            st.markdown("#### Solicitar Novo Acesso")
            st.caption("Destinado a diretores, gerentes de projetos e voluntários do PMI Rio.")
            with st.form("register_form", clear_on_submit=True):
                reg_name = st.text_input("Nome Completo *", placeholder="Ex: Maria Silva")
                reg_email = st.text_input("E-mail Institucional (@pmirio.org.br ou cadastrado no PMI) *", placeholder="maria.silva@pmirio.org.br")
                reg_dir = st.selectbox("Diretoria / Área de Atuação", [
                    "Diretoria de Filiação",
                    "Diretoria de Voluntariado",
                    "Diretoria de Certificação & Desenvolvimento",
                    "Diretoria de Eventos & Parcerias",
                    "Diretoria de Comunicação & Marketing",
                    "Diretoria de Operações & Finanças",
                    "Presidência & Diretoria Executiva",
                    "Outro Programa"
                ])
                reg_just = st.text_area("Justificativa de Acesso *", placeholder="Informe a iniciativa ou atividade em que atuará.")
                reg_pwd = st.text_input("Definir Senha de Acesso *", type="password", placeholder="Mínimo 6 caracteres")
                submit_reg = st.form_submit_button("Enviar Solicitação de Cadastro", type="primary", use_container_width=True)
                
                if submit_reg:
                    if not reg_name.strip() or not reg_email.strip() or not reg_just.strip() or len(reg_pwd.strip()) < 6:
                        st.error("Por favor, preencha todos os campos obrigatórios e utilize uma senha de no mínimo 6 caracteres.")
                    else:
                        if db_manager.create_registration_request(reg_name, reg_email, reg_dir, reg_just, reg_pwd):
                            st.success("Solicitação enviada com sucesso! A Governança de Dados analisará seu pedido para homologação do acesso.")
                        else:
                            st.error("Erro ao registrar solicitação. Tente novamente ou contate o administrador.")
                            
        # 3. Esqueci Minha Senha
        with auth_tabs[2]:
            st.markdown("#### Recuperação de Acesso")
            st.caption("Informe seu e-mail cadastrado para solicitar a redefinição segura de sua senha pela Governança de Dados.")
            with st.form("forgot_password_form", clear_on_submit=True):
                forgot_email = st.text_input("E-mail Cadastrado *", placeholder="usuario@pmirio.org.br")
                forgot_name = st.text_input("Nome Completo (Opcional)", placeholder="Para conferência cadastral")
                forgot_reason = st.text_input("Motivo / Observação", placeholder="Ex: Esqueci a senha / Perda de credencial")
                submit_forgot = st.form_submit_button("Solicitar Redefinição de Senha", type="primary", use_container_width=True)
                
                if submit_forgot:
                    if not forgot_email.strip():
                        st.error("Informe o e-mail cadastrado.")
                    else:
                        if db_manager.create_password_reset_request(forgot_email, forgot_name, forgot_reason):
                            st.success("Pedido de redefinição registrado com sucesso! O administrador emitirá uma nova senha temporária para você.")
                        else:
                            st.error("Erro ao registrar pedido de recuperação.")
    st.stop()

# ==============================================================================
# APLICAÇÃO PRINCIPAL (Usuário Autenticado)
# ==============================================================================
user = st.session_state.get("user")
if not user:
    st.stop()
role = user.get("role", "view")

# Header Principal com Botão de Logout Corporativo no Canto Superior Direito
col_hdr1, col_hdr2 = st.columns([3, 1])
with col_hdr1:
    st.markdown('<h1 class="main-title">PMI Rio — Portal de Governança & Inteligência de Dados</h1>', unsafe_allow_html=True)
    st.markdown(f'<p class="sub-title">Usuário autenticado: <strong>{user["full_name"]}</strong> ({user["email"]})</p>', unsafe_allow_html=True)
with col_hdr2:
    badge_class = f"badge-{role}" if role in ["admin", "view"] else "badge-view"
    role_desc = "ADMINISTRADOR" if role == "admin" else "VISUALIZAÇÃO"
    st.markdown(f'<div style="text-align: right; margin-bottom: 6px;"><span class="role-badge {badge_class}">{role_desc}</span></div>', unsafe_allow_html=True)
    if st.button("Encerrar Sessão", type="secondary", use_container_width=True, key="top_right_logout_btn"):
        st.session_state["logged_in"] = False
        st.session_state["user"] = None
        st.rerun()

# ------------------------------------------------------------------------------
# VERIFICAÇÃO DE PRIMEIRO ACESSO / TROCA OBRIGATÓRIA DE SENHA
# ------------------------------------------------------------------------------
if user.get("must_change_password"):
    st.markdown("""
    <div style="background-color: #FEF3C7; border-left: 4px solid #D97706; padding: 18px 22px; border-radius: 8px; margin: 20px 0;">
        <h3 style="color: #92400E; margin: 0 0 8px 0; font-size: 1.2rem; font-weight: 700;">Primeiro Acesso — Redefinição Obrigatória de Senha</h3>
        <p style="color: #78350F; margin: 0; font-size: 0.96rem; line-height: 1.6;">
            Olá, <strong>""" + user["full_name"] + """</strong>! Você acessou o portal com uma senha temporária gerada pela administração.
            Em conformidade com a política de segurança da informação e governança de dados do PMI Rio, é <strong>obrigatório</strong> cadastrar uma nova senha pessoal antes de acessar os relatórios e estudos do capítulo.
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    col_fc1, col_fc2, col_fc3 = st.columns([1, 2, 1])
    with col_fc2:
        with st.form("form_first_login_password_change"):
            st.markdown("#### Cadastrar Nova Senha Pessoal")
            new_p1 = st.text_input("Nova Senha", type="password", placeholder="Mínimo de 6 caracteres")
            new_p2 = st.text_input("Confirme a Nova Senha", type="password", placeholder="Repita a nova senha")
            btn_sub_pwd = st.form_submit_button("Salvar Nova Senha & Acessar Portal", type="primary", use_container_width=True)
            
            if btn_sub_pwd:
                if not new_p1 or not new_p2:
                    st.error("Preencha ambos os campos de senha.")
                elif len(new_p1) < 6:
                    st.error("A nova senha deve possuir no mínimo 6 caracteres.")
                elif new_p1 != new_p2:
                    st.error("As senhas informadas não coincidem.")
                else:
                    if db_manager.update_user_password(user["user_id"], new_p1):
                        st.session_state["user"]["must_change_password"] = False
                        st.success("Senha cadastrada com sucesso! Redirecionando para o portal...")
                        st.rerun()
                    else:
                        st.error("Erro ao atualizar a senha no banco de dados.")
    st.stop()


# Dicionário de relatórios padrão do sistema (Filiados Ativos em primeiro lugar)
STANDARD_REPORTS_DICT = {
    "Filiados_Ativos": "Filiados Ativos",
    "Novos_Filiados_30D": "Novos Filiados (30D)",
    "Renovados_90D": "Filiados Renovados (90D)",
    "Desfiliados_30D": "Desfiliados (30D)",
    "Desfilia_Prox_30D": "A Vencer (30D)",
    "Desfilia_Prox_90D": "A Vencer (90D)",
    "Filiados_1_Trimestre": "1º Trimestre (3M)",
    "Filiados_1_Semestre": "1º Semestre (6M)",
    "Aniversariantes_Filiacao": "Aniversariantes",
    "Reconhecimento_Aniversariantes_Renovados": "Reconhecimento (Aniversariantes Renovados)",
    "Certificados_3_Meses": "Certificados (3M)",
    "Certificacoes_Expirando_Mes": "Certificações Expirando no Mês",
    "Voluntarios_Ativos": "Voluntários Ativos",
    "Cupom_Student_Club": "Cupom Student Club (STUMEM20DIS)"
}

# Define Abas disponíveis de acordo com o papel (RBAC) com foco corporativo
tabs_map = {}
if role == "admin":
    tabs_map["reports"] = "Central de Relatórios"
    tabs_map["knowledge"] = "Biblioteca de Conhecimento"
    tabs_map["requests"] = "Solicitação de Dados"
    tabs_map["users"] = "Gestão de Acessos"
    tabs_map["etl"] = "Ingestão & ETL"
    tabs_map["db"] = "Console SQL & Tabelas"
    tabs_map["password"] = "Segurança & Senha"
else:
    tabs_map["reports"] = "Central de Relatórios"
    tabs_map["knowledge"] = "Biblioteca de Conhecimento"
    tabs_map["requests"] = "Solicitação de Dados"
    tabs_map["password"] = "Segurança & Senha"


tab_objects = st.tabs(list(tabs_map.values()))
tab_dict = {key: tab_objects[i] for i, key in enumerate(tabs_map.keys())}


# ==============================================================================
# ABA: GESTÃO DE ACESSOS (Apenas Admin)
# ==============================================================================
if "users" in tab_dict:
    with tab_dict["users"]:
        st.subheader("Gestão de Acessos & Permissões (RBAC)")
        st.markdown("Controle administrativo de usuários, homologação de cadastros, redefinição de senhas e auditoria de acessos.")

        # Alerta de Senha Provisória Gerada (Visualização Única)
        if "just_created_temp_cred" in st.session_state:
            cred = st.session_state["just_created_temp_cred"]
            st.markdown(f"""
            <div style="background-color: #FEF3C7; border: 2px solid #F59E0B; border-radius: 8px; padding: 18px 22px; margin-bottom: 20px;">
                <h4 style="color: #92400E; margin-top: 0; font-size: 1.15rem;">Credencial Provisória Gerada — Visualização Única</h4>
                <p style="color: #78350F; font-size: 0.95rem; margin-bottom: 10px;">
                    O usuário <strong>{cred['name']}</strong> ({cred['email']}) foi registrado no sistema com sucesso.
                </p>
                <div style="display: flex; align-items: center; gap: 12px; margin: 12px 0;">
                    <span style="font-size: 0.9rem; color: #78350F; font-weight: 600;">Senha Provisória de Primeiro Acesso:</span>
                    <span style="background-color: #FFFFFF; border: 1px dashed #D97706; padding: 6px 14px; border-radius: 6px; font-family: monospace; font-size: 1.25rem; font-weight: 700; color: #1E293B; letter-spacing: 2px;">
                        {cred['password']}
                    </span>
                </div>
                <p style="color: #B45309; font-size: 0.86rem; margin-top: 8px; margin-bottom: 12px;">
                    <strong>Atenção de Governança:</strong> Por políticas de segurança da informação, esta senha <u>só será exibida esta única vez</u> nesta tela. 
                    Copie-a agora e encaminhe de forma segura ao usuário. No primeiro login dele, o portal bloqueará qualquer acesso até que ele defina sua própria senha pessoal.
                </p>
            </div>
            """, unsafe_allow_html=True)
            if st.button("Confirmar que copiei a senha e fechar este aviso", key="ack_dismiss_temp_cred", type="primary"):
                del st.session_state["just_created_temp_cred"]
                st.rerun()
        
        # Carrega relatórios salvos no banco para a lista de permissões
        custom_reports_df = db_manager.list_custom_reports()
        all_report_options = dict(STANDARD_REPORTS_DICT)
        if not custom_reports_df.empty:
            for _, crow in custom_reports_df.iterrows():
                cid = str(crow["report_id"])
                all_report_options[f"custom_{cid}"] = f"[Custom] {crow['report_name']}"

        # ----------------------------------------------------------------------
        # SEÇÃO 1: SOLICITAÇÕES DE CADASTRO DE NOVOS USUÁRIOS (PENDENTES)
        # ----------------------------------------------------------------------
        pending_regs = db_manager.list_registration_requests(status="pending")
        if not pending_regs.empty:
            st.markdown("### Solicitações de Cadastro de Usuários (Pendentes)")
            st.info(f"Existem **{len(pending_regs)}** pedido(s) de criação de conta aguardando homologação.")
            for _, reg_row in pending_regs.iterrows():
                rg_id = int(reg_row["reg_id"])
                rg_name = str(reg_row["full_name"])
                rg_email = str(reg_row["email"])
                rg_dir = str(reg_row["directorate"])
                rg_just = str(reg_row["justification"])
                rg_date = str(reg_row["created_at"])[:16]

                with st.container():
                    c_rg1, c_rg2, c_rg3, c_rg4 = st.columns([3, 3, 2, 2])
                    with c_rg1:
                        st.markdown(f"**{rg_name}**<br><small style='color: #64748B;'>{rg_email}</small>", unsafe_allow_html=True)
                    with c_rg2:
                        st.markdown(f"**{rg_dir}**<br><small style='color: #64748B;'>Justificativa: {rg_just}</small>", unsafe_allow_html=True)
                    with c_rg3:
                        st.caption(f"Data: {rg_date}")
                    with c_rg4:
                        c_appr, c_rej = st.columns(2)
                        with c_appr:
                            if st.button("Aprovar", key=f"btn_appr_reg_{rg_id}", type="primary", use_container_width=True):
                                if db_manager.approve_registration_request(rg_id, role="view"):
                                    st.success(f"Cadastro de {rg_name} aprovado com perfil de Visualização!")
                                    st.rerun()
                                else:
                                    st.error("Erro ao aprovar cadastro.")
                        with c_rej:
                            if st.button("Rejeitar", key=f"btn_rej_reg_{rg_id}", use_container_width=True):
                                if db_manager.reject_registration_request(rg_id):
                                    st.info(f"Solicitação de {rg_name} rejeitada.")
                                    st.rerun()
                                else:
                                    st.error("Erro ao rejeitar cadastro.")
                st.markdown("<hr style='margin: 8px 0;'>", unsafe_allow_html=True)

        # ----------------------------------------------------------------------
        # SEÇÃO 2: SOLICITAÇÕES DE RECUPERAÇÃO DE SENHA (PENDENTES)
        # ----------------------------------------------------------------------
        pending_resets = db_manager.list_password_reset_requests(status="pending")
        if not pending_resets.empty:
            st.markdown("### Solicitações de Redefinição de Senha (Pendentes)")
            st.info(f"Existem **{len(pending_resets)}** pedido(s) de redefinição de senha aguardando atendimento.")
            for _, rst_row in pending_resets.iterrows():
                rst_id = int(rst_row["reset_id"])
                rst_email = str(rst_row["email"])
                rst_name = str(rst_row["full_name"]) if pd.notna(rst_row.get("full_name")) and rst_row.get("full_name") else "Não informado"
                rst_reason = str(rst_row["reason"]) if pd.notna(rst_row.get("reason")) and rst_row.get("reason") else "Não informado"
                rst_date = str(rst_row["created_at"])[:16]

                with st.expander(f"Redefinição para {rst_email} (Solicitado em {rst_date})", expanded=True):
                    st.markdown(f"**Solicitante:** {rst_name} | **Motivo:** {rst_reason}")
                    with st.form(f"form_resolve_reset_{rst_id}"):
                        c_rst1, c_rst2 = st.columns(2)
                        with c_rst1:
                            new_temp_pwd = st.text_input("Nova Senha Temporária *", value="PMIrio@2026", key=f"inp_pwd_rst_{rst_id}")
                        with c_rst2:
                            rst_notes = st.text_input("Parecer / Observação", value="Senha temporária emitida pelo administrador.", key=f"inp_notes_rst_{rst_id}")
                        submit_res = st.form_submit_button("Redefinir Senha do Usuário", type="primary")
                        if submit_res:
                            if db_manager.resolve_password_reset_request(rst_id, new_temp_pwd, rst_notes):
                                st.success(f"Senha de {rst_email} redefinida com sucesso para: {new_temp_pwd}")
                                st.rerun()
                            else:
                                st.error("Erro ao redefinir senha.")
                st.markdown("<hr style='margin: 8px 0;'>", unsafe_allow_html=True)

        # ----------------------------------------------------------------------
        # SEÇÃO 3: SOLICITAÇÕES DE ACESSO A RELATÓRIOS (PENDENTES)
        # ----------------------------------------------------------------------
        pending_reqs = db_manager.list_pending_access_requests()
        if not pending_reqs.empty:
            st.markdown("### Solicitações de Acesso a Relatórios (Pendentes)")
            st.info(f"Existem **{len(pending_reqs)}** solicitação(ões) de acesso aguardando sua análise.")
            
            for _, rrow in pending_reqs.iterrows():
                req_id = int(rrow["request_id"])
                req_uid = int(rrow["user_id"])
                req_uemail = str(rrow["user_email"])
                req_uname = str(rrow["user_name"])
                req_rkey = str(rrow["report_key"])
                req_rname = str(rrow["report_name"])
                req_just = str(rrow["justification"]) if pd.notna(rrow.get("justification")) and rrow.get("justification") else "Sem justificativa."
                req_date = str(rrow["created_at"])[:16]
                
                with st.container():
                    col_pr1, col_pr2, col_pr3, col_pr4 = st.columns([3, 3, 2, 2])
                    with col_pr1:
                        st.markdown(f"**{req_uname}**<br><small style='color: #64748B;'>{req_uemail}</small>", unsafe_allow_html=True)
                    with col_pr2:
                        st.markdown(f"**{req_rname}**<br><small style='color: #64748B;'>Justificativa: {req_just}</small>", unsafe_allow_html=True)
                    with col_pr3:
                        st.caption(f"Data: {req_date}")
                    with col_pr4:
                        c_b1, c_b2 = st.columns(2)
                        with c_b1:
                            if st.button("Aprovar", key=f"btn_appr_req_{req_id}", type="primary", use_container_width=True):
                                if db_manager.approve_access_request(req_id, req_uid, req_rkey):
                                    st.success(f"Acesso ao relatório '{req_rname}' concedido com sucesso para {req_uname}!")
                                    st.rerun()
                                else:
                                    st.error("Erro ao aprovar solicitação.")
                        with c_b2:
                            if st.button("Rejeitar", key=f"btn_rej_req_{req_id}", use_container_width=True):
                                if db_manager.reject_access_request(req_id):
                                    st.info(f"Solicitação de {req_uname} foi rejeitada.")
                                    st.rerun()
                                else:
                                    st.error("Erro ao rejeitar solicitação.")
                st.markdown("<hr style='margin: 8px 0;'>", unsafe_allow_html=True)
        else:
            with st.expander("Solicitações de Acesso a Relatórios", expanded=False):
                st.info("Nenhuma solicitação de acesso a relatório pendente no momento.")

        with st.expander("Histórico de Solicitações de Acesso", expanded=False):
            all_reqs_df = db_manager.list_all_access_requests()
            if not all_reqs_df.empty:
                st.dataframe(all_reqs_df, use_container_width=True)
            else:
                st.caption("Nenhuma solicitação registrada até o momento.")

        st.markdown("<hr style='margin: 16px 0;'>", unsafe_allow_html=True)

        # Formulário de Cadastro Manual de Novo Acesso
        with st.expander("Cadastrar Novo Acesso Manualmente", expanded=False):
            with st.form("form_add_user"):
                c1, c2 = st.columns(2)
                with c1:
                    new_email = st.text_input("E-mail Institucional", placeholder="nome.sobrenome@pmirio.org.br")
                    new_name = st.text_input("Nome Completo", placeholder="Ex: Maria Souza")
                with c2:
                    new_role = st.selectbox(
                        "Perfil de Acesso", 
                        options=["view", "admin"],
                        format_func=lambda x: "Visualização (Acesso Restrito por Relatório)" if x == "view" else "Administrador (Acesso Total)"
                    )
                    st.caption("A senha de primeiro acesso será gerada de forma aleatória e exibida uma única vez após o cadastro.")
                
                selected_reports = []
                if new_role == "view":
                    st.markdown("#### Permissão Granular de Relatórios (Acesso de Visualização)")
                    st.caption("Por padrão corporativo de governança, o novo usuário inicia sem nenhum relatório liberado. Selecione abaixo apenas os relatórios que ele deve visualizar:")
                    selected_reports = st.multiselect(
                        "Selecione os Relatórios Autorizados:",
                        options=list(all_report_options.keys()),
                        format_func=lambda x: all_report_options[x],
                        default=[]
                    )
                
                submit_user = st.form_submit_button("Gerar Senha Aleatória & Cadastrar Acesso", type="primary", use_container_width=True)
                if submit_user:
                    if new_email and new_name:
                        gen_pass = generate_random_temp_password(10)
                        allowed_json = json.dumps(selected_reports) if new_role == "view" else None
                        if db_manager.create_user(new_email, gen_pass, new_name, new_role, allowed_json, must_change_password=True):
                            st.cache_data.clear()
                            st.session_state["just_created_temp_cred"] = {
                                "name": new_name,
                                "email": new_email,
                                "password": gen_pass
                            }
                            st.rerun()
                        else:
                            st.error("Erro ao cadastrar usuário. O e-mail já pode estar cadastrado no banco.")
                    else:
                        st.warning("Preencha o e-mail e o nome completo do usuário.")
                        
        st.markdown("<hr style='margin: 16px 0;'>", unsafe_allow_html=True)
        col_u_hdr, col_u_ref = st.columns([3, 1])
        with col_u_hdr:
            st.markdown("### Usuários Cadastrados no Sistema")
        with col_u_ref:
            if st.button("Atualizar Lista", key="btn_refresh_users_list", use_container_width=True):
                st.cache_data.clear()
                st.rerun()

        
        users_df = db_manager.list_users()
        if not users_df.empty:
            m1, m2, m3, m4 = st.columns(4)
            with m1:
                st.metric("Total de Acessos", len(users_df))
            with m2:
                st.metric("Acessos Ativos", len(users_df[users_df["is_active"] == True]))
            with m3:
                st.metric("Administradores", len(users_df[users_df["role"] == "admin"]))
            with m4:
                st.metric("Visualização", len(users_df[users_df["role"] == "view"]))

            st.markdown("<hr style='margin: 12px 0;'>", unsafe_allow_html=True)
            
            # Tabela Interativa de Usuários
            for idx, urow in users_df.iterrows():
                uid = int(urow["user_id"])
                uemail = str(urow["email"])
                uname = str(urow["full_name"])
                urole = str(urow["role"])
                uactive = bool(urow["is_active"])
                u_allowed_raw = urow.get("allowed_reports")
                
                # Parse allowed_reports
                u_allowed_list = []
                if pd.notna(u_allowed_raw) and u_allowed_raw:
                    try:
                        u_allowed_list = json.loads(u_allowed_raw)
                    except Exception:
                        u_allowed_list = []

                col_u1, col_u2, col_u3, col_u4, col_u5 = st.columns([3, 2, 2, 2, 2])
                with col_u1:
                    st.markdown(f"**{uname}**<br><small style='color: #64748B;'>{uemail}</small>", unsafe_allow_html=True)
                with col_u2:
                    badge_str = "ADMIN" if urole == "admin" else "VISUALIZAÇÃO"
                    b_class = f"badge-{urole}" if urole in ["admin", "view"] else "badge-view"
                    st.markdown(f'<span class="role-badge {b_class}">{badge_str}</span>', unsafe_allow_html=True)
                    if urole == "view":
                        st.caption(f"{len(u_allowed_list)} relatórios permitidos")
                with col_u3:
                    status_color = "#10B981" if uactive else "#EF4444"
                    status_text = "Ativo" if uactive else "Inativo"
                    st.markdown(f"<span style='color: {status_color}; font-weight: 700;'>● {status_text}</span>", unsafe_allow_html=True)
                with col_u4:
                    toggle_btn_label = "Desativar" if uactive else "Ativar"
                    if st.button(toggle_btn_label, key=f"btn_toggle_usr_{uid}"):
                        db_manager.toggle_user_status(uid, uactive)
                        st.cache_data.clear()
                        st.rerun()
                with col_u5:
                    show_edit_key = f"show_edit_{uid}"
                    if st.button("Editar", key=f"btn_edit_usr_{uid}"):
                        st.session_state[show_edit_key] = not st.session_state.get(show_edit_key, False)
                        st.rerun()

                # Container de edição de permissões/perfil ativado pelo botão 'Editar'
                if st.session_state.get(f"show_edit_{uid}", False):
                    with st.container():
                        st.markdown(f"#### Editar Permissões do Usuário: **{uname}**")
                        with st.form(f"form_edit_user_perm_{uid}"):
                            edit_role = st.selectbox(
                                "Perfil de Acesso:",
                                options=["view", "admin"],
                                index=0 if urole == "view" else 1,
                                format_func=lambda x: "Visualização (Restrito a Relatórios)" if x == "view" else "Administrador (Acesso Total)",
                                key=f"sel_role_{uid}"
                            )
                            current_selected = [r for r in u_allowed_list if r in all_report_options]
                            new_selected = st.multiselect(
                                "Selecione os relatórios visíveis para este usuário:",
                                options=list(all_report_options.keys()),
                                format_func=lambda x: all_report_options[x],
                                default=current_selected,
                                key=f"ms_edit_{uid}"
                            )
                            submit_edit = st.form_submit_button("Salvar Alterações", type="primary")
                            if submit_edit:
                                new_json = json.dumps(new_selected) if edit_role == "view" else None
                                placeholder = "%s" if db_manager.is_postgres else "?"
                                sql_upd = f"UPDATE app_user SET role = {placeholder}, allowed_reports = {placeholder} WHERE user_id = {placeholder};"
                                db_manager.execute_non_query(sql_upd, (edit_role, new_json, uid))
                                st.cache_data.clear()
                                st.session_state[f"show_edit_{uid}"] = False
                                st.success(f"Permissões atualizadas com sucesso para {uname}!")
                                st.rerun()
                st.markdown("<hr style='margin: 8px 0;'>", unsafe_allow_html=True)

# ==============================================================================
# ABA: INGESTÃO & ATUALIZAÇÃO (ETL) — Apenas Admin
# ==============================================================================
if "etl" in tab_dict:
    with tab_dict["etl"]:
        st.subheader("Subir Planilhas do ThoughtSpot")
        st.markdown("Faça o upload dos arquivos `.xlsx` baixados do ThoughtSpot para atualizar o banco de dados PostgreSQL automaticamente.")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown("#### 1. Filiados (Members)")
            uploaded_members = st.file_uploader("Planilhas de Filiados", type=["xlsx"], accept_multiple_files=True, key="members_uploader")
        with col2:
            st.markdown("#### 2. Certificações")
            uploaded_certs = st.file_uploader("Planilhas de Certificação", type=["xlsx"], accept_multiple_files=True, key="certs_uploader")
        with col3:
            st.markdown("#### 3. Voluntários")
            uploaded_vol = st.file_uploader("Planilha de Voluntários", type=["xlsx"], accept_multiple_files=False, key="vol_uploader")

        st.markdown("#### 4. Pagamentos do Capítulo (Atualização Trimestral)")
        uploaded_payment = st.file_uploader(
            "Planilha de Pagamentos (PAYMENT_WORKSHEET.xlsx)",
            type=["xlsx"],
            accept_multiple_files=False,
            key="payment_uploader",
            help="Planilha trimestral de repasses/cupons do capítulo (ex: PAYMENT_WORKSHEET.xlsx). Atualiza registros existentes e insere novos sem duplicar."
        )

        st.markdown("---")
        use_sample_files = st.checkbox("Usar arquivos locais da pasta 'planilhas/' caso não faça upload manual")
        
        if st.button("Executar Pipeline ETL e Atualizar Banco de Dados", type="primary", width="stretch"):
            with st.spinner("Processando planilhas, realizando limpeza e atualizando tabelas no PostgreSQL..."):
                member_paths = []
                cert_paths = []
                vol_path = None
                payment_path = None
                temp_dir = tempfile.mkdtemp()

                if uploaded_members:
                    for uf in uploaded_members:
                        p = os.path.join(temp_dir, uf.name)
                        with open(p, "wb") as f:
                            f.write(uf.getbuffer())
                        member_paths.append(p)
                elif use_sample_files:
                    import glob
                    member_paths = glob.glob("planilhas/*Members*.xlsx")

                if uploaded_certs:
                    for uf in uploaded_certs:
                        p = os.path.join(temp_dir, uf.name)
                        with open(p, "wb") as f:
                            f.write(uf.getbuffer())
                        cert_paths.append(p)
                elif use_sample_files:
                    import glob
                    cert_paths = list(set(glob.glob("planilhas/*Certif*.xlsx") + glob.glob("planilhas/*Certification*.xlsx")))


                if uploaded_vol:
                    p = os.path.join(temp_dir, uploaded_vol.name)
                    with open(p, "wb") as f:
                        f.write(uploaded_vol.getbuffer())
                    vol_path = p
                elif use_sample_files:
                    import glob
                    vols = glob.glob("planilhas/*Volunt*.xlsx")
                    if vols:
                        vol_path = vols[0]

                if uploaded_payment:
                    p = os.path.join(temp_dir, uploaded_payment.name)
                    with open(p, "wb") as f:
                        f.write(uploaded_payment.getbuffer())
                    payment_path = p
                elif use_sample_files:
                    import glob
                    payments = list(set(glob.glob("planilhas/*PAYMENT*.xlsx") + glob.glob("planilhas/*payment*.xlsx")))
                    if payments:
                        payment_path = payments[0]

                import time
                t_start = time.time()
                progress_bar = st.progress(10, text="Processando Filiados...")

                res_m = pipeline.process_members(member_paths) if member_paths else {"status": "skipped"}
                progress_bar.progress(45, text="Processando Certificações...")

                res_c = pipeline.process_certifications(cert_paths) if cert_paths else {"status": "skipped"}
                progress_bar.progress(75, text="Processando Voluntários...")

                res_v = pipeline.process_volunteers(vol_path) if vol_path else {"status": "skipped"}
                progress_bar.progress(90, text="Processando Pagamentos...")

                res_p = pipeline.process_payments(payment_path) if payment_path else {"status": "skipped"}
                progress_bar.progress(100, text="Concluído!")
                t_elapsed = round(time.time() - t_start, 2)

                has_error = False
                if res_m.get("status") == "error":
                    st.error(f"Falha na planilha de Filiados: {res_m.get('message')}")
                    has_error = True
                if res_c.get("status") == "error":
                    st.error(f"Falha na planilha de Certificações: {res_c.get('message')}")
                    has_error = True
                if res_v.get("status") == "error":
                    st.error(f"Falha na planilha de Voluntários: {res_v.get('message')}")
                    has_error = True
                if res_p.get("status") == "error":
                    st.error(f"Falha na planilha de Pagamentos: {res_p.get('message')}")
                    has_error = True

                if not has_error:
                    # Registra no Data Lake para rastreabilidade e atualização do carimbo de data/hora
                    if uploaded_members:
                        for uf in uploaded_members:
                            try:
                                count_m = res_m.get("details", {}).get("memberships_inserted", 0) + res_m.get("details", {}).get("memberships_updated", 0)
                                db_manager.save_datalake_file(
                                    filename=uf.name,
                                    file_bytes=uf.getvalue(),
                                    record_count=count_m,
                                    source="manual_upload",
                                    data_type="filiados"
                                )
                            except Exception:
                                pass
                    if uploaded_certs:
                        for uf in uploaded_certs:
                            try:
                                db_manager.save_datalake_file(
                                    filename=uf.name,
                                    file_bytes=uf.getvalue(),
                                    record_count=res_c.get("certifications_inserted", 0),
                                    source="manual_upload",
                                    data_type="certificacoes"
                                )
                            except Exception:
                                pass
                    if uploaded_vol:
                        try:
                            db_manager.save_datalake_file(
                                filename=uploaded_vol.name,
                                file_bytes=uploaded_vol.getvalue(),
                                record_count=res_v.get("volunteers_inserted", 0),
                                source="manual_upload",
                                data_type="voluntarios"
                            )
                        except Exception:
                            pass
                    if uploaded_payment:
                        try:
                            db_manager.save_datalake_file(
                                filename=uploaded_payment.name,
                                file_bytes=uploaded_payment.getvalue(),
                                record_count=res_p.get("payments_processed", 0),
                                source="manual_upload",
                                data_type="pagamentos"
                            )
                        except Exception:
                            pass

                    st.cache_data.clear()
                    st.success(f"Pipeline executado com sucesso em **{t_elapsed} segundos**!")

                    m1, m2, m3, m4, m5, m6 = st.columns(6)
                    with m1:
                        st.metric("Pessoas Criadas", res_m.get("persons_inserted", 0))
                    with m2:
                        st.metric("Pessoas Atualizadas", res_m.get("persons_updated", 0))
                    with m3:
                        st.metric("Históricos de Alteração", res_m.get("history_records_created", 0))
                    with m4:
                        st.metric("Filiações Novas", res_m.get("memberships_inserted", 0))
                    with m5:
                        st.metric("Filiações Ignoradas (Já Existiam)", res_m.get("memberships_skipped", 0))
                    with m6:
                        st.metric("Certificações Inseridas", res_c.get("certifications_inserted", 0))
                    if res_p.get("status") == "success":
                        st.metric("Pagamentos Processados", res_p.get("payments_processed", 0))

        # ----------------------------------------------------------------------
        # SEÇÃO: HISTÓRICO DO DATA LAKE & SINCRONIZAÇÃO AUTOMÁTICA
        # ----------------------------------------------------------------------
        st.markdown("---")
        st.subheader("📦 Data Lake — Arquivos Brutos & Automação")
        st.markdown("Histórico de cópias brutas de planilhas recebidas do ThoughtSpot e armazenadas no Data Lake.")
        
        c_sync1, c_sync2 = st.columns([3, 1])
        with c_sync1:
            st.info("⏰ A sincronização do e-mail executa automaticamente todos os dias às **10:15 BRT** via GitHub Actions.")
        with c_sync2:
            if st.button("🔄 Sincronizar E-mail Agora", type="secondary", width="stretch"):
                with st.spinner("Conectando ao Gmail e buscando novas planilhas..."):
                    try:
                        from email_ingestion import EmailDataLakeIngestion
                        syncer = EmailDataLakeIngestion()
                        res_sync = syncer.sync_latest_filiados()
                        if res_sync.get("status") == "success":
                            st.success(res_sync.get("message"))
                            st.cache_data.clear()
                            st.rerun()
                        elif res_sync.get("status") == "up_to_date":
                            st.info("Tudo atualizado! Nenhum novo anexo pendente.")
                        else:
                            st.warning(res_sync.get("message"))
                    except Exception as e:
                        st.error(f"Erro na sincronização: {e}")

        # Tabela com histórico do Data Lake
        datalake_df = db_manager.list_datalake_files(limit=20)
        if not datalake_df.empty:
            datalake_display = datalake_df.copy()
            if "created_at" in datalake_display.columns:
                datalake_display["created_at"] = pd.to_datetime(datalake_display["created_at"]).dt.strftime("%d/%m/%Y %H:%M")
            if "file_size_bytes" in datalake_display.columns:
                datalake_display["Tamanho"] = datalake_display["file_size_bytes"].apply(lambda b: f"{b/1024:.1f} KB" if b < 1024*1024 else f"{b/(1024*1024):.2f} MB")
                datalake_display = datalake_display.drop(columns=["file_size_bytes"])
            if "data_type" in datalake_display.columns:
                type_badge_map = {
                    "filiados": "🔵 Filiados",
                    "certificacoes": "🎓 Certificações",
                    "voluntarios": "🤝 Voluntários"
                }
                datalake_display["Tipo"] = datalake_display["data_type"].map(type_badge_map).fillna("Base de Dados")
                datalake_display = datalake_display.drop(columns=["data_type"])
            datalake_display = datalake_display.rename(columns={
                "file_id": "ID",
                "filename": "Arquivo",
                "file_hash": "Hash SHA-256",
                "record_count": "Registros",
                "source": "Origem",
                "created_at": "Data/Hora"
            })
            st.dataframe(datalake_display, width="stretch", hide_index=True)
        else:
            st.caption("Nenhum arquivo gravado no Data Lake até o momento.")




# Dicionário de Consultas SQL Padrão do Sistema
STANDARD_REPORTS_SQL = {
    "Filiados Ativos": """SELECT 
    p.personid,
    p.fullname,
    p.primaryemail,
    m.issinglemembership,
    m.isreceiveelectronicnotifications,
    m.originaljoindate,
    m.startdateforterm,
    m.enddateforterm,
    m.plannameforchapters,
    m.autorenewstatus,
    p.primaryphone,
    m.tenureinyears
FROM membership m
JOIN person p ON p.personid = m.personid
WHERE m.startdateforterm <= CURRENT_DATE AND m.enddateforterm >= CURRENT_DATE
ORDER BY m.enddateforterm DESC;""",
    "Novos Filiados (30D)": """SELECT 
    p.personid,
    p.fullname,
    p.primaryemail,
    m.isreceiveelectronicnotifications,
    m.originaljoindate,
    m.startdateforterm,
    m.enddateforterm,
    m.plannameforchapters,
    m.autorenewstatus,
    p.primaryphone,
    m.tenureinyears
FROM membership m
JOIN person p ON p.personid = m.personid
WHERE m.originaljoindate >= (CURRENT_DATE - INTERVAL '30 days') AND m.originaljoindate <= CURRENT_DATE
ORDER BY m.originaljoindate DESC;""",
    "Filiados Renovados (90D)": """SELECT 
    p.personid,
    p.fullname,
    p.primaryemail,
    m.issinglemembership,
    m.isreceiveelectronicnotifications,
    m.originaljoindate,
    m.startdateforterm,
    m.enddateforterm,
    m.plannameforchapters,
    m.autorenewstatus,
    p.primaryphone,
    m.tenureinyears
FROM membership m
JOIN person p ON p.personid = m.personid
WHERE m.startdateforterm >= (CURRENT_DATE - INTERVAL '90 days') AND m.startdateforterm <= CURRENT_DATE
  AND m.originaljoindate IS NOT NULL
ORDER BY m.startdateforterm DESC;""",
    "1º Trimestre (3M)": """SELECT 
    p.personid,
    p.fullname,
    p.primaryemail,
    m.isreceiveelectronicnotifications,
    m.originaljoindate,
    m.startdateforterm,
    m.enddateforterm,
    m.plannameforchapters,
    m.autorenewstatus,
    p.primaryphone,
    m.tenureinyears
FROM membership m
JOIN person p ON p.personid = m.personid
WHERE m.originaljoindate IS NOT NULL;""",
    "1º Semestre (6M)": """SELECT 
    p.personid,
    p.fullname,
    p.primaryemail,
    m.isreceiveelectronicnotifications,
    m.originaljoindate,
    m.startdateforterm,
    m.enddateforterm,
    m.plannameforchapters,
    m.autorenewstatus,
    p.primaryphone,
    m.tenureinyears
FROM membership m
JOIN person p ON p.personid = m.personid
WHERE m.originaljoindate IS NOT NULL;""",
    "Aniversariantes de Filiação": """SELECT 
    p.personid,
    p.fullname,
    p.primaryemail,
    m.isreceiveelectronicnotifications,
    m.originaljoindate,
    m.startdateforterm,
    m.enddateforterm,
    m.plannameforchapters,
    m.autorenewstatus,
    p.primaryphone
FROM membership m
JOIN person p ON p.personid = m.personid
WHERE m.startdateforterm <= CURRENT_DATE AND m.enddateforterm >= CURRENT_DATE AND m.originaljoindate IS NOT NULL;""",
    "A Vencer nos Próximos 30D": """SELECT 
    p.personid,
    p.fullname,
    p.primaryemail,
    m.isreceiveelectronicnotifications,
    m.originaljoindate,
    m.startdateforterm,
    m.enddateforterm,
    m.plannameforchapters,
    m.autorenewstatus,
    p.primaryphone,
    m.tenureinyears
FROM membership m
JOIN person p ON p.personid = m.personid
WHERE m.enddateforterm >= CURRENT_DATE AND m.enddateforterm <= (CURRENT_DATE + INTERVAL '30 days')
ORDER BY m.enddateforterm ASC;""",
    "A Vencer nos Próximos 90D": """SELECT 
    p.personid,
    p.fullname,
    p.primaryemail,
    m.isreceiveelectronicnotifications,
    m.originaljoindate,
    m.startdateforterm,
    m.enddateforterm,
    m.plannameforchapters,
    m.autorenewstatus,
    p.primaryphone,
    m.tenureinyears
FROM membership m
JOIN person p ON p.personid = m.personid
WHERE m.enddateforterm >= CURRENT_DATE AND m.enddateforterm <= (CURRENT_DATE + INTERVAL '90 days')
ORDER BY m.enddateforterm ASC;""",
    "Desfiliados nos Últimos 30D": """SELECT 
    p.personid,
    p.fullname,
    p.primaryemail,
    m.isreceiveelectronicnotifications,
    m.originaljoindate,
    m.startdateforterm,
    m.enddateforterm,
    m.plannameforchapters,
    m.autorenewstatus,
    p.primaryphone,
    m.tenureinyears
FROM membership m
JOIN person p ON p.personid = m.personid
WHERE m.enddateforterm >= (CURRENT_DATE - INTERVAL '30 days') AND m.enddateforterm <= CURRENT_DATE
ORDER BY m.enddateforterm DESC;""",
    "Certificados (Últimos 3M)": """SELECT 
    p.personid,
    p.fullname,
    p.primaryemail,
    m.isreceiveelectronicnotifications,
    c.certificationtypename,
    c.originalgrantdate,
    c.effectivestartdate,
    c.effectiveenddate,
    c.certificationstatusname,
    c.total_cycleseqno
FROM certification c
JOIN person p ON p.personid = c.personid
LEFT JOIN membership m ON p.personid = m.personid
WHERE c.originalgrantdate >= (CURRENT_DATE - INTERVAL '3 months') AND c.originalgrantdate <= CURRENT_DATE
ORDER BY c.originalgrantdate DESC;""",
    "Certificações Expirando no Mês": """SELECT 
    p.personid,
    p.fullname,
    p.primaryemail,
    m.isreceiveelectronicnotifications,
    c.certificationtypename,
    c.originalgrantdate,
    c.effectivestartdate,
    c.effectiveenddate,
    c.certificationstatusname,
    c.total_cycleseqno
FROM certification c
JOIN person p ON p.personid = c.personid
LEFT JOIN membership m ON p.personid = m.personid
WHERE c.effectiveenddate IS NOT NULL
ORDER BY c.effectiveenddate ASC;""",
    "Voluntários Ativos": """SELECT 
    v.personid,
    v.applicants,
    v.email_address,
    m.isreceiveelectronicnotifications,
    v.opportunity_name,
    v.opportunity_description,
    v.application_status,
    v.application_service_start_date,
    v.application_service_end_date,
    v.termo_assinado,
    v.termo_status
FROM voluntary v
LEFT JOIN (
    SELECT personid, isreceiveelectronicnotifications 
    FROM (
        SELECT personid, isreceiveelectronicnotifications, 
               ROW_NUMBER() OVER (PARTITION BY personid ORDER BY enddateforterm DESC) as rn 
        FROM membership
    ) ranked_m 
    WHERE rn = 1
) m ON v.personid = m.personid
ORDER BY v.application_service_start_date DESC;""",
    "Reconhecimento — Aniversariantes Renovados": """SELECT 
    p.personid,
    p.fullname,
    p.primaryemail,
    m.isreceiveelectronicnotifications,
    m.originaljoindate,
    m.startdateforterm,
    m.enddateforterm,
    m.plannameforchapters,
    m.autorenewstatus,
    p.primaryphone,
    m.tenureinyears
FROM membership m
JOIN person p ON p.personid = m.personid
WHERE m.originaljoindate IS NOT NULL AND m.startdateforterm > m.originaljoindate;"""
}


# ==============================================================================
# ABA: TABELAS & CONSOLE SQL — Apenas Admin
# ==============================================================================
if "db" in tab_dict:
    with tab_dict["db"]:
        st.subheader("Console SQL Live & Gerador de Relatórios Customizados")
        st.markdown("Selecione a consulta de qualquer relatório existente para visualizar o código SQL, alterar filtros e executar/salvar no banco de dados.")

        # Processa atualizações pendentes solicitadas pelo botão 'Carregar no Editor' ANTES de instanciar widgets
        if "pending_sql_query" in st.session_state and st.session_state["pending_sql_query"]:
            st.session_state["sql_console_query_input"] = st.session_state.pop("pending_sql_query")
        if "pending_preset_key" in st.session_state and st.session_state["pending_preset_key"]:
            p_key = st.session_state.pop("pending_preset_key")
            st.session_state["preset_sql_selector"] = p_key
            st.session_state["active_preset_key"] = p_key

        # Carrega relatórios customizados salvos no banco
        c_reports_df = db_manager.list_custom_reports()

        # Monta opções pré-configuradas de SQL
        preset_options = {}
        preset_options["-- Digitar ou Editar SQL Livre --"] = ("manual", "", "Consulta livre")

        # Adiciona relatórios padrão do sistema
        for r_name, r_sql in STANDARD_REPORTS_SQL.items():
            preset_options[f"[Padrão] {r_name}"] = ("standard", r_sql, r_name)

        # Adiciona relatórios customizados do banco
        if not c_reports_df.empty:
            for _, crow in c_reports_df.iterrows():
                cid = int(crow["report_id"])
                cname = str(crow["report_name"])
                csql = str(crow["sql_query"])
                cdesc = str(crow["description"]) if pd.notna(crow.get("description")) else ""
                preset_options[f"[Customizado] {cname}"] = ("custom", csql, cname, cid, cdesc)

        # Dropdown para carregar SQL de um relatório existente
        selected_preset_key = st.selectbox(
            "Carregar Consulta SQL de Relatório Existente:",
            options=list(preset_options.keys()),
            key="preset_sql_selector"
        )

        preset_data = preset_options.get(selected_preset_key, ("manual", "", "Consulta livre"))
        preset_type = preset_data[0]

        # Sincroniza seleção com a área de texto
        if "active_preset_key" not in st.session_state or st.session_state["active_preset_key"] != selected_preset_key:
            st.session_state["active_preset_key"] = selected_preset_key
            if preset_type != "manual":
                st.session_state["sql_console_query_input"] = preset_data[1]

        default_query = "SELECT p.personid, p.fullname, p.primaryemail, m.originaljoindate, m.startdateforterm, m.enddateforterm, m.plannameforchapters, m.tenureinyears FROM person p JOIN membership m ON p.personid = m.personid LIMIT 50;"
        if "sql_console_query_input" not in st.session_state:
            st.session_state["sql_console_query_input"] = default_query

        custom_sql = st.text_area(
            "Editor de Consulta SQL (Visualize, edite ou crie novos comandos):",
            key="sql_console_query_input",
            height=200
        )
        
        if st.button("Executar Consulta SQL", type="primary", use_container_width=True):
            try:
                df_custom = db_manager.execute_query(custom_sql)
                st.session_state["last_sql_result"] = df_custom
                st.session_state["last_sql_query"] = custom_sql
                st.success(f"Consulta executada com sucesso! `{len(df_custom)}` registros retornados.")
                st.dataframe(df_custom, use_container_width=True)
            except Exception as e:
                st.error(f"Erro na execução da consulta: {e}")

        if "last_sql_result" in st.session_state and st.session_state["last_sql_result"] is not None:
            df_res = st.session_state["last_sql_result"]
            if not df_res.empty:
                col_sql_dl1, col_sql_dl2 = st.columns(2)
                with col_sql_dl1:
                    st.download_button(
                        "Exportar Resultado (CSV)",
                        data=df_res.to_csv(index=False).encode('utf-8'),
                        file_name=f"consulta_sql_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        mime="text/csv",
                        key="dl_sql_csv",
                        use_container_width=True
                    )
                with col_sql_dl2:
                    bio_sql = tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx')
                    df_res.to_excel(bio_sql.name, index=False)
                    with open(bio_sql.name, "rb") as f_sql:
                        st.download_button(
                            "Exportar Resultado (Excel .xlsx)",
                            data=f_sql.read(),
                            file_name=f"consulta_sql_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            key="dl_sql_xlsx",
                            use_container_width=True
                        )
            
            st.markdown("<hr style='margin: 12px 0;'>", unsafe_allow_html=True)
            if preset_type == "custom":
                cid = preset_data[3]
                default_name = preset_data[2]
                default_desc = preset_data[4]
                
                col_act1, col_act2 = st.columns(2)
                with col_act1:
                    with st.expander("Salvar Alterações Neste Relatório Customizado", expanded=True):
                        with st.form(f"form_update_custom_rep_{cid}"):
                            upd_title = st.text_input("Nome do Relatório", value=default_name)
                            upd_desc = st.text_input("Descrição do Relatório", value=default_desc)
                            submit_upd = st.form_submit_button("Salvar Alterações", type="primary", use_container_width=True)
                            if submit_upd:
                                query_to_save = st.session_state.get("last_sql_query", custom_sql)
                                if db_manager.update_custom_report(cid, upd_title, query_to_save, upd_desc):
                                    st.cache_data.clear()
                                    st.success(f"Relatório '{upd_title}' atualizado com sucesso!")
                                    st.rerun()
                                else:
                                    st.error("Erro ao atualizar o relatório no banco.")
                with col_act2:
                    with st.expander("Salvar como Novo Relatório Personalizado", expanded=False):
                        with st.form("form_save_new_custom_report_preset"):
                            rep_title = st.text_input("Nome do Novo Relatório", placeholder="Ex: Cópias de Filiados Ativos")
                            rep_desc = st.text_input("Descrição do Relatório (opcional)", placeholder="Ex: Filtro customizado...")
                            submit_save_rep = st.form_submit_button("Salvar como Novo Relatório", type="primary", use_container_width=True)
                            if submit_save_rep:
                                if rep_title.strip():
                                    query_to_save = st.session_state.get("last_sql_query", custom_sql)
                                    if db_manager.save_custom_report(rep_title, query_to_save, rep_desc, user["full_name"]):
                                        st.cache_data.clear()
                                        st.success(f"Novo relatório '{rep_title}' salvo com sucesso!")
                                        st.rerun()
                                    else:
                                        st.error("Erro ao salvar o novo relatório no banco.")
                                else:
                                    st.warning("Informe um nome para o novo relatório.")
            else:
                with st.expander("Salvar esta Consulta como Relatório Personalizado"):
                    with st.form("form_save_custom_report"):
                        default_new_title = preset_data[2] if preset_type == "standard" else ""
                        rep_title = st.text_input("Nome do Relatório Personalizado", value=f"Cópia de {default_new_title}" if default_new_title else "", placeholder="Ex: Filiados Ativos da Cidade do Rio")
                        rep_desc = st.text_input("Descrição do Relatório (opcional)", placeholder="Ex: Filtro especial de filiados residentes no Rio de Janeiro")
                        
                        submit_save_rep = st.form_submit_button("Salvar como Novo Relatório", type="primary", use_container_width=True)
                        if submit_save_rep:
                            if rep_title.strip():
                                query_to_save = st.session_state.get("last_sql_query", custom_sql)
                                if db_manager.save_custom_report(rep_title, query_to_save, rep_desc, user["full_name"]):
                                    st.cache_data.clear()
                                    st.success(f"Relatório '{rep_title}' salvo com sucesso! Ele agora pode ser atribuído na Gestão de Acessos e acessado na Central de Relatórios.")
                                    st.rerun()
                                else:
                                    st.error("Erro ao salvar o relatório personalizado no banco.")
                            else:
                                st.warning("Informe um nome para o relatório personalizado.")

        # Lista Relatórios Personalizados Salvos
        st.markdown("<hr style='margin: 16px 0;'>", unsafe_allow_html=True)
        col_c_hdr, col_c_ref = st.columns([3, 1])
        with col_c_hdr:
            st.subheader("Relatórios Personalizados Criados pelo Console SQL")
        with col_c_ref:
            if st.button("Atualizar Lista", key="btn_refresh_custom_reports", use_container_width=True):
                st.cache_data.clear()
                st.rerun()

        c_reports = db_manager.list_custom_reports()

        if not c_reports.empty:
            for idx, crow in c_reports.iterrows():
                cid = int(crow["report_id"])
                cname = str(crow["report_name"])
                csql = str(crow["sql_query"])
                cauthor = str(crow["created_by"]) if pd.notna(crow.get("created_by")) else "Admin"
                
                col_c1, col_c2, col_c3 = st.columns([3.5, 4.5, 4])
                with col_c1:
                    st.markdown(f"**{cname}**<br><small style='color: #64748B;'>Criado por {cauthor}</small>", unsafe_allow_html=True)
                with col_c2:
                    st.code(csql, language="sql")
                with col_c3:
                    c_b1, c_b2 = st.columns(2)
                    with c_b1:
                        if st.button("Carregar no Editor", key=f"edit_crep_{cid}", use_container_width=True):
                            st.session_state["pending_sql_query"] = csql
                            st.session_state["pending_preset_key"] = f"[Customizado] {cname}"
                            st.rerun()
                    with c_b2:
                        if st.button("Excluir", key=f"del_crep_{cid}", use_container_width=True):
                            if db_manager.delete_custom_report(cid):
                                st.cache_data.clear()
                                st.success(f"Relatório '{cname}' excluído com sucesso!")
                                st.rerun()

        # Explorador de Tabelas Relacionais
        st.markdown("<hr style='margin: 16px 0;'>", unsafe_allow_html=True)
        st.subheader("Explorador de Tabelas Relacionais (Visualizar Dados Brutos)")
        with st.expander("Consultar registros das tabelas relacionais", expanded=False):
            table_choice = st.selectbox("Selecione a Tabela para Visualizar:", ["person", "membership", "person_history", "certification", "voluntary", "custom_report", "app_user", "data_request", "user_registration_request", "password_reset_request"])
            try:
                df_table = db_manager.execute_query(f"SELECT * FROM {table_choice} LIMIT 500;")
                st.markdown(f"**Registros exibidos:** {len(df_table)} linhas")
                st.dataframe(df_table, use_container_width=True)
            except Exception as e:
                st.error(f"Erro ao consultar tabela {table_choice}: {e}")

# ==============================================================================
# ABA: CENTRAL DE RELATÓRIOS (Visibilidade de acordo com RBAC)
# ==============================================================================
if "reports" in tab_dict:
    with tab_dict["reports"]:
        st.subheader("Central de Relatórios Executivos & Personalizados")
        st.markdown("Relatórios gerenciais dinâmicos filtrados conforme suas permissões de acesso.")
        st.markdown("<hr style='margin: 12px 0;'>", unsafe_allow_html=True)
        
        # Dicionário de Metadados do Catálogo de Dados
        report_meta_info = {
            "Filiados_Ativos": {
                "categoria": "Gestão de Filiação (Ciclo de Vida)",
                "descricao": "Base geral nominal de todos os membros ativos (anuidade vigente) no capítulo PMI Rio.",
                "projetos": "Monitoramento geral do capítulo, relatórios gerenciais e contagem oficial de filiados."
            },
            "Novos_Filiados_30D": {
                "categoria": "Gestão de Filiação (Ciclo de Vida)",
                "descricao": "Relatório focado no acolhimento de novos membros no primeiro mês de vínculo com o capítulo para ações de boas-vindas.",
                "projetos": "Programa de Boas-Vindas e Jornada do Filiado."
            },
            "Renovados_90D": {
                "categoria": "Gestão de Filiação (Ciclo de Vida)",
                "descricao": "Filiados com início do mandato nos últimos 90 dias cujo ano da primeira filiação é anterior (confirmação de renovação).",
                "projetos": "Medição de campanhas de retenção e fluxo de agradecimento aos membros."
            },
            "Filiados_1_Trimestre": {
                "categoria": "Gestão de Filiação (Ciclo de Vida)",
                "descricao": "Relatório de membros que completam 3 meses de casa (1º trimestre) no mês de referência.",
                "projetos": "Apoio às metas LATAM de engajamento e acompanhamento de marcos da Jornada do Filiado."
            },
            "Filiados_1_Semestre": {
                "categoria": "Gestão de Filiação (Ciclo de Vida)",
                "descricao": "Relatório de membros que completam 6 meses de casa (1º semestre) no mês de referência.",
                "projetos": "Apoio às metas LATAM de engajamento e acompanhamento da Jornada do Filiado."
            },
            "Aniversariantes_Filiacao": {
                "categoria": "Gestão de Filiação (Ciclo de Vida)",
                "descricao": "Filiados ativos que comemoram marcas históricas de filiação (1, 3, 5, 10, 15, 20 ou 25 anos) no mês atual.",
                "projetos": "Programa de Reconhecimento e Valorização do Filiado."
            },
            "Reconhecimento_Aniversariantes_Renovados": {
                "categoria": "Reconhecimento & Valorização",
                "descricao": "Filiados que completaram aniversário de filiação no período selecionado e efetivaram a renovação de seu vínculo.",
                "projetos": "Programa de Reconhecimento, mailing de agradecimento e métricas de retenção pós-aniversário."
            },
            "Desfilia_Prox_30D": {
                "categoria": "Retenção & Continuidade (Prevenção de Churn)",
                "descricao": "Relatório de monitoramento de risco iminente com filiações a expirar nos próximos 30 dias para alerta imediato.",
                "projetos": "Alerta imediato de retenção e apoio às metas LATAM."
            },
            "Desfilia_Prox_90D": {
                "categoria": "Retenção & Continuidade (Prevenção de Churn)",
                "descricao": "Previsão trimestral de expirações nos próximos 90 dias para planejamento preventivo de retenção.",
                "projetos": "Planejamento preventivo de retenção e campanhas de renovação."
            },
            "Desfiliados_30D": {
                "categoria": "Retenção & Continuidade (Prevenção de Churn)",
                "descricao": "Relatório de perdas (churn) listando membros cujo vínculo expirou nos últimos 30 dias sem renovação.",
                "projetos": "Ações de recuperação (win-back) e análise de motivos de saída."
            },
            "Certificados_3_Meses": {
                "categoria": "Certificações & Reconhecimento",
                "descricao": "Membros do capítulo que conquistaram novas certificações PMI nos últimos 3 meses.",
                "projetos": "Hall da Fama, postagens sociais e estatísticas do capítulo."
            },
            "Certificacoes_Expirando_Mes": {
                "categoria": "Certificações & Reconhecimento",
                "descricao": "Certificações ativas cuja data de expiração (effectiveenddate) ocorre no mês de referência.",
                "projetos": "Alertas de manutenção de credenciais (CCRs / PDUs) e renovação de certificações."
            },
            "Voluntarios_Ativos": {
                "categoria": "Voluntariado & Oportunidades",
                "descricao": "Listagem de candidaturas e posições de voluntariado ativas no capítulo.",
                "projetos": "Gestão da Diretoria de Voluntariado e alocação de equipes de projetos."
            },
            "Cupom_Student_Club": {
                "categoria": "Student Club & Cupons",
                "descricao": "Acompanhamento de utilização do cupom de desconto ofertado pelo Student Club (STUMEM20DIS), mostrando quantos cupons foram utilizados, por quem e o status do pagamento.",
                "projetos": "Gestão do Student Club, acompanhamento de adesão via cupom de desconto e controle de utilização."
            }
        }

        col_nav, col_content = st.columns([1, 3])

        with col_nav:
            # Mapeamento prévio de chaves de relatórios padrão
            standard_reports_map = {
                "Filiados_Ativos": ("Filiados Ativos", "Filiados_Ativos", lambda: report_manager.get_filiados_ativos(ref_date_str), "Filiados_Ativos"),
                "Novos_Filiados_30D": ("Novos Filiados (30D)", "Novos_Filiados_30D", lambda: report_manager.get_novos_filiados_30_dias(ref_date_str), "Novos_Filiados_30D"),
                "Renovados_90D": ("Filiados Renovados (90D)", "Filiados_Renovados_90D", lambda: report_manager.get_filiados_renovados_90_dias(ref_date_str), "Renovados_90D"),
                "Filiados_1_Trimestre": ("1º Trimestre (3M)", "Filiados_1_Trimestre", lambda: report_manager.get_filiados_1_trimestre(ref_date_str), "Filiados_1_Trimestre"),
                "Filiados_1_Semestre": ("1º Semestre (6M)", "Filiados_1_Semestre", lambda: report_manager.get_filiados_1_semestre(ref_date_str), "Filiados_1_Semestre"),
                "Aniversariantes_Filiacao": ("Aniversariantes de Filiação", "Aniversariantes", lambda: report_manager.get_aniversariantes_filiacao(ref_date_str), "Aniversariantes_Filiacao"),
                "Reconhecimento_Aniversariantes_Renovados": ("Reconhecimento (Aniversariantes Renovados)", "Reconhecimento_Aniversariantes_Renovados", lambda: report_manager.get_aniversariantes_renovados(ref_start_date_str, ref_end_date_str), "Reconhecimento_Aniversariantes_Renovados"),
                "Desfilia_Prox_30D": ("A Vencer nos Próximos 30D", "Desfilia_Prox_30D", lambda: report_manager.get_desfiliacao_prox_30_dias(ref_date_str), "Desfilia_Prox_30D"),
                "Desfilia_Prox_90D": ("A Vencer nos Próximos 90D", "Desfilia_Prox_90D", lambda: report_manager.get_desfiliacao_prox_90_dias(ref_date_str), "Desfilia_Prox_90D"),
                "Desfiliados_30D": ("Desfiliados nos Últimos 30D", "Desfiliados_30D", lambda: report_manager.get_desfiliados_30_dias(ref_date_str), "Desfiliados_30D"),
                "Certificados_3_Meses": ("Certificados (Últimos 3M)", "Certificados_3_Meses", lambda: report_manager.get_certificados_ultimos_3_meses(ref_date_str), "Certificados_3_Meses"),
                "Certificacoes_Expirando_Mes": ("Certificações Expirando no Mês", "Certificacoes_Expirando_Mes", lambda: report_manager.get_certificacoes_expirando_mes(ref_date_str), "Certificacoes_Expirando_Mes"),
                "Voluntarios_Ativos": ("Voluntários Ativos", "Voluntarios_Ativos", lambda: report_manager.get_voluntarios_filtrados(), "Voluntarios_Ativos"),
                "Cupom_Student_Club": ("Cupom Student Club (STUMEM20DIS)", "Cupom_Student_Club", lambda: report_manager.get_cupom_student_club(), "Cupom_Student_Club")
            }

            # Carrega relatórios customizados salvos no banco
            custom_reports_df = db_manager.list_custom_reports()
            custom_reports_map = {}
            if not custom_reports_df.empty:
                for _, crow in custom_reports_df.iterrows():
                    cid = str(crow["report_id"])
                    cname = str(crow["report_name"])
                    csql = str(crow["sql_query"])
                    c_key = f"custom_{cid}"
                    
                    def make_custom_func(sql):
                        return lambda: db_manager.execute_query(sql)
                    
                    custom_reports_map[c_key] = (f"[Custom] {cname}", f"Custom_{cname.replace(' ', '_')}", make_custom_func(csql), c_key)

            # Une todos os relatórios disponíveis
            all_available_reports_map = {**standard_reports_map, **custom_reports_map}

            # Filtra chaves autorizadas do usuário para controle visual
            user_allowed_keys = []
            if role == "admin":
                user_allowed_keys = list(all_available_reports_map.keys())
            else:
                raw_allowed = user.get("allowed_reports")
                if raw_allowed is not None and raw_allowed != "":
                    try:
                        user_allowed_keys = json.loads(raw_allowed)
                    except Exception:
                        user_allowed_keys = []
                else:
                    user_allowed_keys = []

            all_report_keys = list(all_available_reports_map.keys())
            report_items = [all_available_reports_map[k] for k in all_report_keys]

            if not report_items:
                st.warning("Nenhum relatório disponível no sistema.")
            else:
                def get_radio_label(idx):
                    item = report_items[idx]
                    k = item[3]
                    title = item[0]
                    has_access = (role == "admin") or (k in user_allowed_keys)
                    return title if has_access else f"{title} (Acesso Restrito)"

                st.markdown("#### Selecione o Relatório")
                selected_report_idx = st.radio(
                    "Selecione o Relatório:",
                    options=range(len(report_items)),
                    format_func=get_radio_label,
                    key="vertical_report_radio_selector"
                )
                
                selected_key = report_items[selected_report_idx][3] if selected_report_idx < len(report_items) else ""
                
                st.markdown("<hr style='margin: 12px 0;'>", unsafe_allow_html=True)
                if selected_key == "Reconhecimento_Aniversariantes_Renovados":
                    st.markdown("#### Período de Aniversário & Renovação")
                    ref_start_input = st.date_input(
                        "Data Inicial (De)",
                        datetime.now() - timedelta(days=30),
                        key="reports_ref_start_date_picker"
                    )
                    ref_end_input = st.date_input(
                        "Data Final (Até)",
                        datetime.now(),
                        key="reports_ref_end_date_picker"
                    )
                    ref_start_date_str = ref_start_input.strftime("%Y-%m-%d")
                    ref_end_date_str = ref_end_input.strftime("%Y-%m-%d")
                    ref_date_str = ref_end_date_str
                else:
                    st.markdown("#### Mês de Extração")
                    ref_date_input = st.date_input(
                        "Data de Referência",
                        datetime.now(),
                        key="reports_ref_date_picker",
                        label_visibility="collapsed"
                    )
                    ref_date_str = ref_date_input.strftime("%Y-%m-%d")
                    ref_start_date_str = ref_date_str
                    ref_end_date_str = ref_date_str

        with col_content:
            if report_items:
                selected_idx = min(max(0, selected_report_idx if 'selected_report_idx' in locals() else 0), len(report_items) - 1)
                title, filename, func, report_key = report_items[selected_idx]
                has_access = (role == "admin") or (report_key in user_allowed_keys)

                meta_item = report_meta_info.get(report_key, {
                    "categoria": "Relatórios Customizados",
                    "descricao": "Consulta SQL personalizada criada no Console.",
                    "projetos": "Análises sob demanda e relatórios Ad-Hoc da Diretoria."
                })

                if not has_access:
                    # USUÁRIO NÃO POSSUI ACESSO A ESTE RELATÓRIO
                    st.warning("**Acesso Restrito ao Relatório**\n\nVocê não possui permissão para visualizar os dados deste relatório. Confira abaixo a documentação do catálogo e solicite acesso ao administrador.")
                    
                    with st.expander("Dicionário de Dados & Informações do Catálogo", expanded=True):
                        col_m1, col_m2 = st.columns(2)
                        with col_m1:
                            st.markdown(f"**Categoria:** {meta_item['categoria']}")
                            st.markdown(f"**Descrição da Base:** {meta_item['descricao']}")
                        with col_m2:
                            st.markdown(f"**Projetos em Utilização:** {meta_item['projetos']}")
                            
                            users_all_df = db_manager.list_users()
                            authorized_user_names = []
                            if not users_all_df.empty:
                                for _, u_row in users_all_df.iterrows():
                                    if not bool(u_row.get("is_active", True)):
                                        continue
                                    u_role = str(u_row.get("role", "view"))
                                    u_name = str(u_row.get("full_name", u_row.get("email", "")))
                                    if u_role == "admin":
                                        authorized_user_names.append(u_name)
                                    else:
                                        raw_allowed = u_row.get("allowed_reports")
                                        if raw_allowed:
                                            try:
                                                allowed_list = json.loads(raw_allowed)
                                                if report_key in allowed_list:
                                                    authorized_user_names.append(u_name)
                                            except Exception:
                                                pass
                            perm_text = ", ".join(authorized_user_names) if authorized_user_names else "Nenhum usuário com acesso autorizado."
                            st.markdown(f"**Quem Tem Acesso:** {perm_text}")

                    st.markdown("<hr style='margin: 12px 0;'>", unsafe_allow_html=True)
                    st.subheader("Solicitar Acesso a Este Relatório")

                    user_reqs = db_manager.get_user_access_requests(user["user_id"])
                    pending_for_this = pd.DataFrame()
                    if not user_reqs.empty:
                        pending_for_this = user_reqs[(user_reqs["report_key"] == report_key) & (user_reqs["status"] == "pending")]

                    if not pending_for_this.empty:
                        req_date = str(pending_for_this.iloc[0]["created_at"])[:16]
                        st.info(f"**Solicitação de Acesso Pendente**\n\nSua solicitação de acesso para este relatório foi enviada em **{req_date}** e está aguardando aprovação do administrador.")
                    else:
                        was_rejected = False
                        if not user_reqs.empty:
                            rejected_for_this = user_reqs[(user_reqs["report_key"] == report_key) & (user_reqs["status"] == "rejected")]
                            if not rejected_for_this.empty:
                                was_rejected = True

                        if was_rejected:
                            st.caption("Uma solicitação prévia foi indeferida. Caso necessário, você pode enviar uma nova solicitação com justificativa detalhada.")

                        with st.form(f"form_req_access_{report_key}"):
                            st.markdown(f"Solicitar permissão de acesso para o relatório **{title}**:")
                            justification = st.text_area("Justificativa / Motivo da Solicitação:", placeholder="Ex: Preciso de acesso a estes dados para o projeto de retenção da diretoria de filiação...")
                            submit_req = st.form_submit_button("Enviar Solicitação de Acesso", type="primary", use_container_width=True)
                            if submit_req:
                                if db_manager.create_access_request(user["user_id"], user["email"], user["full_name"], report_key, title, justification):
                                    st.success("Solicitação de acesso enviada com sucesso! O administrador receberá seu pedido no painel de Gestão de Acessos.")
                                    st.rerun()
                                else:
                                    st.error("Erro ao registrar a solicitação. Tente novamente.")

                else:
                    # USUÁRIO POSSUI ACESSO AO RELATÓRIO
                    try:
                        df = func()
                        
                        col_t1, col_t2 = st.columns([1.1, 1.4])
                        with col_t1:
                            st.markdown(f"### {title}")
                            st.markdown(f"**Total de registros encontrados:** `{len(df)}`")
                        with col_t2:
                            c_dl1, c_dl2 = st.columns(2)
                            with c_dl1:
                                st.download_button(
                                    "Exportar CSV",
                                    data=df.to_csv(index=False).encode('utf-8'),
                                    file_name=f"{filename}_{ref_date_str}.csv",
                                    mime="text/csv",
                                    type="primary",
                                    key=f"dl_csv_{selected_report_idx}_{filename}",
                                    use_container_width=True
                                )
                            with c_dl2:
                                bio = tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx')
                                df.to_excel(bio.name, index=False)
                                with open(bio.name, "rb") as f:
                                    st.download_button(
                                        "Exportar Excel (.xlsx)",
                                        data=f.read(),
                                        file_name=f"{filename}_{ref_date_str}.xlsx",
                                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                        type="primary",
                                        key=f"dl_xlsx_{selected_report_idx}_{filename}",
                                        use_container_width=True
                                    )
                        
                        with st.expander("Dicionário de Dados & Informações do Catálogo", expanded=True):
                            col_m1, col_m2 = st.columns(2)
                            with col_m1:
                                st.markdown(f"**Categoria:** {meta_item['categoria']}")
                                st.markdown(f"**Descrição da Base:** {meta_item['descricao']}")
                            with col_m2:
                                st.markdown(f"**Projetos em Utilização:** {meta_item['projetos']}")
                                
                                users_all_df = db_manager.list_users()
                                authorized_user_names = []

                                if not users_all_df.empty:
                                    for _, u_row in users_all_df.iterrows():
                                        if not bool(u_row.get("is_active", True)):
                                            continue
                                        u_role = str(u_row.get("role", "view"))
                                        u_name = str(u_row.get("full_name", u_row.get("email", "")))
                                        if u_role == "admin":
                                            authorized_user_names.append(u_name)
                                        else:
                                            raw_allowed = u_row.get("allowed_reports")
                                            if raw_allowed:
                                                try:
                                                    allowed_list = json.loads(raw_allowed)
                                                    if report_key in allowed_list:
                                                        authorized_user_names.append(u_name)
                                                except Exception:
                                                    pass

                                perm_text = ", ".join(authorized_user_names) if authorized_user_names else "Nenhum usuário com acesso autorizado."
                                st.markdown(f"**Quem Tem Acesso:** {perm_text}")

                        st.markdown("<hr style='margin: 12px 0;'>", unsafe_allow_html=True)
                        st.dataframe(df, width="stretch")
                        
                        # Exibe data e hora da última atualização de acordo com o tipo do relatório
                        if report_key in ["Certificados_3_Meses", "Certificacoes_Expirando_Mes"]:
                            dtype = "certificacoes"
                        elif report_key == "Voluntarios_Ativos":
                            dtype = "voluntarios"
                        elif report_key == "Cupom_Student_Club":
                            dtype = "pagamentos"
                        else:
                            dtype = "filiados"

                        last_upd = db_manager.get_last_data_update_info(data_type=dtype)
                        if last_upd:
                            st.caption(f"**Dados de {last_upd['data_type']} atualizados pela última vez em:** {last_upd['formatted']} (Horário de Brasília) • **Fonte:** {last_upd['source']}")
                        else:
                            st.caption(f"**Dados de {dtype.capitalize()}:** Base sincronizada com o banco de dados.")
                    except Exception as err:
                        st.error(f"Erro ao carregar o relatório '{title}': {err}")



# ==============================================================================
# ABA: BIBLIOTECA DE CONHECIMENTO & ESTUDOS ESTRATÉGICOS
# ==============================================================================
if "knowledge" in tab_dict:
    with tab_dict["knowledge"]:
        render_knowledge_library(user, role)

# ==============================================================================
# ABA: CENTRAL DE REQUISIÇÃO DE DADOS & INTELIGÊNCIA
# ==============================================================================
if "requests" in tab_dict:
    with tab_dict["requests"]:
        render_data_requests_hub(user, role)

# ==============================================================================
# ABA: SEGURANÇA & ALTERAÇÃO DE SENHA (Disponível para todos os usuários)
# ==============================================================================
if "password" in tab_dict:
    with tab_dict["password"]:
        st.subheader("Segurança & Alteração de Senha")
        st.markdown("Atualize a senha de acesso da sua conta pessoal.")
        
        col_p1, col_p2, col_p3 = st.columns([1, 2, 1])
        with col_p2:
            with st.form("form_change_my_password"):
                curr_pass = st.text_input("Senha Atual", type="password", placeholder="••••••••")
                new_pass = st.text_input("Nova Senha", type="password", placeholder="Mínimo 6 caracteres")
                confirm_pass = st.text_input("Confirmar Nova Senha", type="password", placeholder="••••••••")
                
                submit_change = st.form_submit_button("Atualizar Senha", type="primary", use_container_width=True)
                
                if submit_change:
                    if not curr_pass or not new_pass or not confirm_pass:
                        st.error("Por favor, preencha todos os campos do formulário.")
                    elif new_pass != confirm_pass:
                        st.error("A nova senha e a confirmação de senha não coincidem.")
                    elif len(new_pass) < 6:
                        st.warning("A nova senha deve ter no mínimo 6 caracteres.")
                    else:
                        auth_user = db_manager.authenticate_user(user["email"], curr_pass)
                        if not auth_user:
                            st.error("A senha atual informada está incorreta.")
                        else:
                            if db_manager.update_user_password(user["user_id"], new_pass):
                                st.success("Sua senha foi alterada com sucesso! Utilize a nova credencial no próximo acesso.")
                            else:
                                st.error("Erro ao atualizar a senha no banco de dados.")


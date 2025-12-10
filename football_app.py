import sys
import sqlite3
import csv
import os
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QLineEdit, QTableWidget, QTableWidgetItem, QTabWidget, QMessageBox,
    QComboBox, QSplitter, QTextEdit, QFileDialog, QTreeWidget, QTreeWidgetItem,
    QFormLayout, QSpinBox, QDateEdit, QGroupBox
)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont, QPalette, QColor
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib import colors
from datetime import datetime
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


# Регистрируем шрифт с поддержкой кириллицы
try:
    # Пытаемся найти системный шрифт Arial Unicode
    if sys.platform == "win32":
        font_path = "C:\\Windows\\Fonts\\arial.ttf"
    elif sys.platform == "darwin":
        font_path = "/Library/Fonts/Arial.ttf"
    else:
        font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    
    if os.path.exists(font_path):
        pdfmetrics.registerFont(TTFont('CustomFont', font_path))
    else:
        # fallback
        pdfmetrics.registerFont(TTFont('CustomFont', "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
except Exception as e:
    print(f"Ошибка при загрузке шрифта: {e}")


DB_PATH = os.path.join(os.path.dirname(__file__), "football_t.db")

# DB helper

class DB:
    def __init__(self, path=DB_PATH):
        self.path = path

    def connect(self):
        return sqlite3.connect(self.path)

    def fetchall(self, query, params=()):
        conn = self.connect()
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows

    def fetchone(self, query, params=()):
        conn = self.connect()
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        cur.close()
        conn.close()
        return row

    def execute(self, query, params=()):
        conn = self.connect()
        cur = conn.cursor()
        try:
            cur.execute(query, params)
            conn.commit()
            last = cur.lastrowid
        except Exception as e:
            conn.rollback()
            cur.close()
            conn.close()
            raise e
        cur.close()
        conn.close()
        return last

db = DB()

# UI components

class TeamsTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        v = QVBoxLayout()
        # Search bar
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search for a team by name or city...")
        self.search_input.returnPressed.connect(self.load_data)
        search_btn = QPushButton("Find")
        search_btn.clicked.connect(self.load_data)
        refresh_btn = QPushButton("Update")
        refresh_btn.clicked.connect(self.load_data)
        export_btn = QPushButton("Export CSV")
        export_btn.clicked.connect(self.export_csv)
        export_pdf_btn = QPushButton("Export PDF")
        export_pdf_btn.clicked.connect(self.export_pdf)
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(search_btn)
        search_layout.addWidget(refresh_btn)
        search_layout.addWidget(export_btn)
        search_layout.addWidget(export_pdf_btn)
        v.addLayout(search_layout)

        # Sort box
        self.sort_box = QComboBox()
        self.sort_box.addItems(["Sorting: none",
                                "Name A→Z",
                                "Name Z→A",
                                "City A→Z",
                                "Year ↑",
                                "Year ↓"])
        self.sort_box.currentIndexChanged.connect(self.load_data)

        search_layout.addWidget(self.search_input)
        search_layout.addWidget(self.sort_box)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["ID","Название","Страна","Тренер","Год основания","Город"])
        self.table.setSortingEnabled(True)
        self.table.cellDoubleClicked.connect(self.on_double)
        v.addWidget(self.table)

        # Quick actions
        actions = QHBoxLayout()
        btn_show_players = QPushButton("Show the composition of the selected team")
        btn_show_players.clicked.connect(self.show_players_for_selected)
        actions.addWidget(btn_show_players)
        v.addLayout(actions)

        self.setLayout(v)
        self.load_data()

    def load_data(self):
        q = self.search_input.text().strip()

        sort = self.sort_box.currentText() if hasattr(self, "sort_box") else "Sorting: none"
        order = ""
        if sort == "Name A→Z":
            order = " ORDER BY name COLLATE NOCASE ASC"
        elif sort == "Name Z→A":
            order = " ORDER BY name COLLATE NOCASE DESC"
        elif sort == "City A→Z":
            order = " ORDER BY city COLLATE NOCASE ASC"
        elif sort == "Year ↑":
            order = " ORDER BY founded_year ASC"
        elif sort == "Year ↓":
            order = " ORDER BY founded_year DESC"

        if q:
            rows = db.fetchall("SELECT team_id,name,country,coach,founded_year,city FROM Teams WHERE (name LIKE ? OR city LIKE ?)" + order,
                               (f"%{q}%", f"%{q}%"))
        else:
            rows = db.fetchall("SELECT team_id,name,country,coach,founded_year,city FROM Teams" + order)
        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                self.table.setItem(i, j, QTableWidgetItem(str(val) if val is not None else ""))
        self.table.resizeColumnsToContents()

    def export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Export CSV", "", "CSV Files (*.csv)")
        if not path:
            return
        rows = []
        for r in range(self.table.rowCount()):
            row = []
            for c in range(self.table.columnCount()):
                item = self.table.item(r,c)
                row.append(item.text() if item else "")
            rows.append(row)
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["ID","Название","Страна","Тренер","Год основания","Город"])
            writer.writerows(rows)
        QMessageBox.information(self, "Export", "CSV saved successfully")

    def export_pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save PDF", "", "PDF Files (*.pdf)")
        if not path:
            return
        if not path.endswith('.pdf'):
            path += '.pdf'
        doc = SimpleDocTemplate(path, pagesize=A4)
        story = []
        style = getSampleStyleSheet()
        # Создаём стиль с поддержкой кириллицы
        title_style = ParagraphStyle(
            'CustomHeading',
            parent=style['Heading1'],
            fontName='CustomFont',
            fontSize=16,
            textColor=colors.black
        )
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=style['Normal'],
            fontName='CustomFont',
            fontSize=10
        )
        story.append(Paragraph("Team List", title_style))
        story.append(Spacer(1, 0.3*inch))
        
        # Собираем данные таблицы
        data = [["ID","Название","Страна","Тренер","Год основания","Город"]]
        for r in range(self.table.rowCount()):
            row = []
            for c in range(self.table.columnCount()):
                item = self.table.item(r,c)
                row.append(item.text() if item else "")
            data.append(row)
        # Создаём таблицу
        table = Table(data, colWidths=[0.6*inch, 1.5*inch, 1*inch, 1.2*inch, 0.9*inch, 0.8*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'CustomFont'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('FONTNAME', (0, 1), (-1, -1), 'CustomFont'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(table)
        story.append(Spacer(1, 0.3*inch))
        story.append(Paragraph(f"Date of creation: {datetime.now().strftime('%d.%m.%Y %H:%M')}", normal_style))
        doc.build(story)
        QMessageBox.information(self, "Save", "PDF saved successfully")

    def on_double(self, row, col):
        team_id_item = self.table.item(row, 0)
        if team_id_item:
            team_id = int(team_id_item.text())
            self.show_players(team_id)

    def show_players(self, team_id):
        rows = db.fetchall("SELECT name,position,number,nationality FROM Players WHERE team_id = ?", (team_id,))
        if not rows:
            QMessageBox.information(self, "Line-up", "Players not found")
            return
        text = "\n".join([f"{r[2]:>2} | {r[0]} — {r[1]} ({r[3]})" for r in rows])
        dlg = QMessageBox(self)
        dlg.setWindowTitle("The composition of the team")
        dlg.setText(text)
        dlg.exec_()

    def show_players_for_selected(self):
        sel = self.table.currentRow()
        if sel < 0:
            QMessageBox.warning(self, "Error", "Select a command in the table")
            return
        team_id = int(self.table.item(sel,0).text())
        self.show_players(team_id)


class PlayersTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        v = QVBoxLayout()
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Player search (name, nation, position)...")
        self.search_input.returnPressed.connect(self.load_data)
        self.pos_filter = QComboBox()
        self.pos_filter.addItem("All positions")
        self.pos_filter.addItems(["GK","RB","CB","LB","CM","RW","LW","ST"])
        self.pos_filter.currentIndexChanged.connect(self.load_data)

        self.sort_box = QComboBox()
        self.sort_box.addItems(["Sorting: none",
                                "Name A→Z",
                                "Name Z→A",
                                "Position A→Z",
                                "Number ↑",
                                "Number ↓"])
        self.sort_box.currentIndexChanged.connect(self.load_data)

        search_btn = QPushButton("Find")
        search_btn.clicked.connect(self.load_data)
        refresh_btn = QPushButton("Update")
        refresh_btn.clicked.connect(self.load_data)
        export_pdf_btn = QPushButton("Export PDF")
        export_pdf_btn.clicked.connect(self.export_pdf)
        search_layout.addWidget(self.search_input)
        search_layout.addWidget(self.pos_filter)
        search_layout.addWidget(self.sort_box)
        search_layout.addWidget(search_btn)
        search_layout.addWidget(refresh_btn)
        search_layout.addWidget(export_pdf_btn)
        v.addLayout(search_layout)

        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(["ID","Имя","Позиция","Номер","Национальность","Команда"])
        self.table.setSortingEnabled(True)
        v.addWidget(self.table)

        self.setLayout(v)
        self.load_data()

    def load_data(self):
        q = self.search_input.text().strip()
        pos = self.pos_filter.currentText()

        sort = self.sort_box.currentText() if hasattr(self, "sort_box") else "Сортировка: нет"
        order = ""
        if sort == "Name A→Z":
            order = " ORDER BY p.name COLLATE NOCASE ASC"
        elif sort == "Name Z→A":
            order = " ORDER BY p.name COLLATE NOCASE DESC"
        elif sort == "Number ↑":
            order = " ORDER BY p.number ASC"
        elif sort == "Number ↓":
            order = " ORDER BY p.number DESC"
        elif sort == "Position A→Z":
            order = " ORDER BY p.position COLLATE NOCASE ASC"

        base = "SELECT p.player_id, p.name, p.position, p.number, p.nationality, t.name FROM Players p LEFT JOIN Teams t ON p.team_id = t.team_id"
        params = []
        conds = []
        if q:
            conds.append("(p.name LIKE ? OR p.nationality LIKE ?)")
            params.extend((f"%{q}%", f"%{q}%"))
        if pos != "All positions":
            conds.append("p.position = ?")
            params.append(pos)
        if conds:
            base += " WHERE " + " AND ".join(conds)
        base += order
        rows = db.fetchall(base, tuple(params))
        self.table.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for j,val in enumerate(row):
                self.table.setItem(i, j, QTableWidgetItem(str(val) if val is not None else ""))
        self.table.resizeColumnsToContents()

    def export_pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save PDF", "", "PDF Files (*.pdf)")
        if not path:
            return
        if not path.endswith('.pdf'):
            path += '.pdf'
        doc = SimpleDocTemplate(path, pagesize=A4, topMargin=0.5*inch)
        story = []
        style = getSampleStyleSheet()
        # Создаём стиль с поддержкой кириллицы
        title_style = ParagraphStyle(
            'CustomHeading',
            parent=style['Heading1'],
            fontName='CustomFont',
            fontSize=16,
            textColor=colors.black
        )
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=style['Normal'],
            fontName='CustomFont',
            fontSize=10
        )
        story.append(Paragraph("Team List", title_style))
        story.append(Spacer(1, 0.2*inch))
        
        data = [["ID","Имя","Позиция","Номер","Национальность","Команда"]]
        for r in range(self.table.rowCount()):
            row = []
            for c in range(self.table.columnCount()):
                item = self.table.item(r,c)
                row.append(item.text() if item else "")
            data.append(row)
        
        table = Table(data, colWidths=[0.5*inch, 1.8*inch, 0.8*inch, 0.6*inch, 1.2*inch, 1.3*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0078d7')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'CustomFont'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f0f0f0')),
            ('FONTNAME', (0, 1), (-1, -1), 'CustomFont'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 9)
        ]))
        story.append(table)
        story.append(Spacer(1, 0.3*inch))
        story.append(Paragraph(f"Date of creation: {datetime.now().strftime('%d.%m.%Y %H:%M')}", normal_style))
        doc.build(story)
        QMessageBox.information(self, "Export", "PDF saved successfully")

class StadiumsTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        v = QVBoxLayout()
        top = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search for a stadium by name or by city...")

        self.sort_box = QComboBox()
        self.sort_box.addItems(["Sort: none",
                                "Name A→Z",
                                "Name Z→A",
                                "Capacity ↓",
                                "Capacity ↑",
                                "City A→Z"])
        self.sort_box.currentIndexChanged.connect(self.load_data)

        search_btn = QPushButton("Find")
        search_btn.clicked.connect(self.load_data)
        refresh_btn = QPushButton("Update")
        refresh_btn.clicked.connect(self.load_data)
        export_pdf_btn = QPushButton("Export PDF")
        export_pdf_btn.clicked.connect(self.export_pdf)
        top.addWidget(self.search_input)
        top.addWidget(self.sort_box)
        top.addWidget(search_btn)
        top.addWidget(refresh_btn)
        top.addWidget(export_pdf_btn)
        v.addLayout(top)

        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["ID","Название","Город","Вместимость","Год постройки"])
        self.table.setSortingEnabled(True)
        v.addWidget(self.table)

        self.setLayout(v)
        self.load_data()

    def load_data(self):
        q = self.search_input.text().strip()

        sort = self.sort_box.currentText() if hasattr(self, "sort_box") else "Sort: none"
        order = ""
        if sort == "Name A→Z":
            order = " ORDER BY name COLLATE NOCASE ASC"
        elif sort == "Name Z→A":
            order = " ORDER BY name COLLATE NOCASE DESC"
        elif sort == "Capacity ↓":
            order = " ORDER BY capacity DESC"
        elif sort == "Capacity ↑":
            order = " ORDER BY capacity ASC"
        elif sort == "City A→Z":
            order = " ORDER BY city COLLATE NOCASE ASC"

        if q:
            rows = db.fetchall("SELECT stadium_id,name,city,capacity,built_year FROM Stadiums WHERE (name LIKE ? OR city LIKE ?)" + order, (f"%{q}%", f"%{q}%"))
        else:
            rows = db.fetchall("SELECT stadium_id,name,city,capacity,built_year FROM Stadiums" + order)
        self.table.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for j,val in enumerate(row):
                self.table.setItem(i,j,QTableWidgetItem(str(val) if val is not None else ""))
        self.table.resizeColumnsToContents()

    def export_pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save PDF", "", "PDF Files (*.pdf)")
        if not path:
            return
        if not path.endswith('.pdf'):
            path += '.pdf'
        doc = SimpleDocTemplate(path, pagesize=A4)
        story = []
        style = getSampleStyleSheet()
        # Создаём стиль с поддержкой кириллицы
        title_style = ParagraphStyle(
            'CustomHeading',
            parent=style['Heading1'],
            fontName='CustomFont',
            fontSize=16,
            textColor=colors.black
        )
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=style['Normal'],
            fontName='CustomFont',
            fontSize=10
        )
        story.append(Paragraph("Team List", title_style))
        story.append(Spacer(1, 0.3*inch))
        
        data = [["ID","Название","Город","Вместимость","Год постройки"]]
        for r in range(self.table.rowCount()):
            row = []
            for c in range(self.table.columnCount()):
                item = self.table.item(r,c)
                row.append(item.text() if item else "")
            data.append(row)
        
        table = Table(data, colWidths=[0.6*inch, 2.2*inch, 1.2*inch, 1.4*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#28a745')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'CustomFont'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#e8f5e9')),
            ('FONTNAME', (0, 1), (-1, -1), 'CustomFont'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(table)
        story.append(Spacer(1, 0.3*inch))
        story.append(Paragraph(f"Date of creation: {datetime.now().strftime('%d.%m.%Y %H:%M')}", normal_style))
        doc.build(story)
        QMessageBox.information(self, "Export", "PDF saved successfully")

class MatchesTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        main_v = QVBoxLayout()
        top_h = QHBoxLayout()
        self.team_filter = QComboBox()
        self.team_filter.addItem("All teams", 0)
        teams = db.fetchall("SELECT team_id,name FROM Teams ORDER BY name")
        for tid, name in teams:
            self.team_filter.addItem(name, tid)
        self.team_filter.currentIndexChanged.connect(self.load_data)
        self.tourn_filter = QComboBox()
        self.tourn_filter.addItem("All tournaments", 0)
        tourns = db.fetchall("SELECT tournament_id,name FROM Tournaments ORDER BY name")
        for tid, name in tourns:
            self.tourn_filter.addItem(name, tid)
        self.tourn_filter.currentIndexChanged.connect(self.load_data)

        # sort for matches
        self.sort_box = QComboBox()
        self.sort_box.addItems(["By date","Host A→Z","Host Z→A","Tournament A→Z","Stadium A→Z"])
        self.sort_box.currentIndexChanged.connect(self.load_data)

        search_btn = QPushButton("Update")
        search_btn.clicked.connect(self.load_data)
        export_pdf_btn = QPushButton("Export PDF")
        export_pdf_btn.clicked.connect(self.export_pdf)        
        top_h.addWidget(QLabel("Team:"))
        top_h.addWidget(self.team_filter)
        top_h.addWidget(QLabel("tournament:"))
        top_h.addWidget(self.tourn_filter)
        top_h.addWidget(QLabel("Sorting:"))
        top_h.addWidget(self.sort_box)
        top_h.addWidget(search_btn)
        top_h.addWidget(export_pdf_btn)
        main_v.addLayout(top_h)

        splitter = QSplitter(Qt.Horizontal)

        # left: table of matches
        left_widget = QWidget()
        left_v = QVBoxLayout()
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels(["ID","Дата","Раунд","Хозяин","Голы","Гость","Голы","Стадион"])
        self.table.setSortingEnabled(True)
        left_v.addWidget(self.table)
        left_widget.setLayout(left_v)
        splitter.addWidget(left_widget)

        # right: bracket (tree)
        right_widget = QWidget()
        right_v = QVBoxLayout()
        right_v.addWidget(QLabel("Tournament grid (tree of rounds)"))
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Round / Match"])
        right_v.addWidget(self.tree)
        right_widget.setLayout(right_v)
        splitter.addWidget(right_widget)

        main_v.addWidget(splitter)
        self.setLayout(main_v)
        self.load_data()

    def load_data(self):
        team_id = self.team_filter.currentData()
        tourn_id = self.tourn_filter.currentData()
        params = []
        conds = []
        if team_id and team_id != 0:
            conds.append("(home_team_id = ? OR away_team_id = ?)")
            params.extend((team_id, team_id))
        if tourn_id and tourn_id != 0:
            conds.append("tournament_id = ?")
            params.append(tourn_id)
        base = """SELECT m.match_id, m.match_date, m.round,
                         th.name, m.home_score,
                         ta.name, m.away_score,
                         s.name
                  FROM Matches m
                  LEFT JOIN Teams th ON m.home_team_id = th.team_id
                  LEFT JOIN Teams ta ON m.away_team_id = ta.team_id
                  LEFT JOIN Stadiums s ON m.stadium_id = s.stadium_id
               """
        if conds:
            base += " WHERE " + " AND ".join(conds)

        # apply sorting choice
        sort = self.sort_box.currentText() if hasattr(self, "sort_box") else "By date"
        if sort == "By date":
            base += " ORDER BY m.match_date"
        elif sort == "Host A→Z":
            base += " ORDER BY th.name COLLATE NOCASE ASC"
        elif sort == "Host Z→A":
            base += " ORDER BY th.name COLLATE NOCASE DESC"
        elif sort == "Tournamend A→Z":
            base += " ORDER BY m.tournament_id"  # tournaments already ordered in combo; alternative join if needed
        elif sort == "Stadium A→Z":
            base += " ORDER BY s.name COLLATE NOCASE ASC"

        rows = db.fetchall(base, tuple(params))
        self.table.setRowCount(len(rows))
        for i,row in enumerate(rows):
            for j,val in enumerate(row):
                self.table.setItem(i,j,QTableWidgetItem(str(val) if val is not None else ""))
        self.table.resizeColumnsToContents()
        # build bracket tree grouped by round
        self.tree.clear()
        rounds = {}
        for r in rows:
            rnd = r[2] or "—"
            rounds.setdefault(rnd, []).append(r)
        for rnd_name in sorted(rounds.keys(), key=lambda x: self.round_sort_key(x)):
            parent = QTreeWidgetItem(self.tree, [rnd_name])
            for match in rounds[rnd_name]:
                mid, mdate, _, home, hs, away, ascore, stadium = match
                label = f"{mdate} — {home} {hs}:{ascore} {away} ({stadium})"
                QTreeWidgetItem(parent, [label])
        self.tree.expandAll()

    def export_pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save PDF", "", "PDF Files (*.pdf)")
        if not path:
            return
        if not path.endswith('.pdf'):
            path += '.pdf'
        doc = SimpleDocTemplate(path, pagesize=A4, topMargin=0.5*inch)
        story = []
        style = getSampleStyleSheet()
        # Создаём стиль с поддержкой кириллицы
        title_style = ParagraphStyle(
            'CustomHeading',
            parent=style['Heading1'],
            fontName='CustomFont',
            fontSize=16,
            textColor=colors.black
        )
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=style['Normal'],
            fontName='CustomFont',
            fontSize=10
        )
        story.append(Paragraph("Team List", title_style))
        story.append(Spacer(1, 0.2*inch))
        
        data = [["ID","Дата","Раунд","Хозяин","Голы","Гость","Голы","Стадион"]]
        for r in range(self.table.rowCount()):
            row = []
            for c in range(self.table.columnCount()):
                item = self.table.item(r,c)
                row.append(item.text() if item else "")
            data.append(row)
        
        table = Table(data, colWidths=[0.5*inch, 0.9*inch, 0.7*inch, 1.2*inch, 0.5*inch, 1.2*inch, 0.5*inch, 1.3*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#ffc107')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'CustomFont'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#fff9e6')),
            ('FONTNAME', (0, 1), (-1, -1), 'CustomFont'),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 8)
        ]))
        story.append(table)
        story.append(Spacer(1, 0.3*inch))
        story.append(Paragraph(f"Date of creation: {datetime.now().strftime('%d.%m.%Y %H:%M')}", normal_style))
        doc.build(story)
        QMessageBox.information(self, "Export", "PDF saved successfully")


    @staticmethod
    def round_sort_key(r):
        order = {"1/8":1, "1/4":2, "1/2":3, "Final":4, "—":99}
        return order.get(r, 50)


class AdminTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        layout = QHBoxLayout()
        left = QVBoxLayout()
        right = QVBoxLayout()

        # --- Команды: добавление / редактирование / удаление ---
        gb_team = QGroupBox("Teams — add/ edit / delete")
        form_team = QFormLayout()
        self.t_select = QComboBox()
        self.t_select.addItem("---", 0)
        self.t_select.currentIndexChanged.connect(self.load_team_for_edit)
        form_team.addRow("Select a team:", self.t_select)

        self.t_name = QLineEdit()
        self.t_country = QLineEdit()
        self.t_coach = QLineEdit()
        self.t_year = QSpinBox(); self.t_year.setRange(1800, 2050); self.t_year.setValue(1900)
        self.t_city = QLineEdit()
        form_team.addRow("Name:", self.t_name)
        form_team.addRow("Country:", self.t_country)
        form_team.addRow("Coach:", self.t_coach)
        form_team.addRow("Year founded:", self.t_year)
        form_team.addRow("City:", self.t_city)

        btns_team_h = QHBoxLayout()
        btn_add_team = QPushButton("Add")
        btn_add_team.clicked.connect(self.add_team)
        btn_update_team = QPushButton("Save edit")
        btn_update_team.clicked.connect(self.update_team)
        btn_delete_team = QPushButton("Delete")
        btn_delete_team.clicked.connect(self.delete_team)
        btns_team_h.addWidget(btn_add_team)
        btns_team_h.addWidget(btn_update_team)
        btns_team_h.addWidget(btn_delete_team)
        form_team.addRow(btns_team_h)
        gb_team.setLayout(form_team)
        left.addWidget(gb_team)

        # --- Игроки: добавление / редактирование / удаление ---
        gb_player = QGroupBox("Plears — add / edit / delete")
        form_player = QFormLayout()
        self.p_select = QComboBox()
        self.p_select.addItem("---", 0)
        self.p_select.currentIndexChanged.connect(self.load_player_for_edit)
        form_player.addRow("Select a plear:", self.p_select)

        self.p_name = QLineEdit()
        self.p_pos = QLineEdit()
        self.p_num = QSpinBox(); self.p_num.setRange(0,99); self.p_num.setValue(10)
        self.p_nat = QLineEdit()
        self.p_team = QComboBox()
        self.refresh_teams_combo()
        form_player.addRow("Name:", self.p_name)
        form_player.addRow("Position:", self.p_pos)
        form_player.addRow("Number:", self.p_num)
        form_player.addRow("Nation:", self.p_nat)
        form_player.addRow("Team:", self.p_team)

        btns_player_h = QHBoxLayout()
        btn_add_player = QPushButton("Add")
        btn_add_player.clicked.connect(self.add_player)
        btn_update_player = QPushButton("Save edit")
        btn_update_player.clicked.connect(self.update_player)
        btn_delete_player = QPushButton("Delete")
        btn_delete_player.clicked.connect(self.delete_player)
        btns_player_h.addWidget(btn_add_player)
        btns_player_h.addWidget(btn_update_player)
        btns_player_h.addWidget(btn_delete_player)
        form_player.addRow(btns_player_h)
        gb_player.setLayout(form_player)
        left.addWidget(gb_player)

        # --- Матчи: добавление / редактирование / удаление ---
        gb_match = QGroupBox("Matches — add / edit / delete")
        form_match = QFormLayout()
        self.m_select = QComboBox()
        self.m_select.addItem("---", 0)
        self.m_select.currentIndexChanged.connect(self.load_match_for_edit)
        form_match.addRow("Select a match:", self.m_select)

        self.m_home = QComboBox(); self.m_away = QComboBox()
        self.refresh_match_team_combos()
        self.m_home_score = QSpinBox(); self.m_home_score.setRange(0,20)
        self.m_away_score = QSpinBox(); self.m_away_score.setRange(0,20)
        self.m_stadium = QComboBox(); self.refresh_stadiums()
        self.m_tournament = QComboBox(); self.refresh_tournaments()
        self.m_date = QDateEdit(); self.m_date.setCalendarPopup(True); self.m_date.setDate(QDate.currentDate())
        self.m_round = QLineEdit()
        form_match.addRow("Homelike:", self.m_home)
        form_match.addRow("Guest:", self.m_away)
        form_match.addRow("The bill home:", self.m_home_score)
        form_match.addRow("The bill guest:", self.m_away_score)
        form_match.addRow("Stadium:", self.m_stadium)
        form_match.addRow("Tournament:", self.m_tournament)
        form_match.addRow("Date:", self.m_date)
        form_match.addRow("Round:", self.m_round)

        btns_match_h = QHBoxLayout()
        btn_add_match = QPushButton("Add")
        btn_add_match.clicked.connect(self.add_match)
        btn_update_match = QPushButton("Save edit")
        btn_update_match.clicked.connect(self.update_match)
        btn_delete_match = QPushButton("Delete")
        btn_delete_match.clicked.connect(self.delete_match)
        btns_match_h.addWidget(btn_add_match)
        btns_match_h.addWidget(btn_update_match)
        btns_match_h.addWidget(btn_delete_match)
        form_match.addRow(btns_match_h)
        gb_match.setLayout(form_match)
        left.addWidget(gb_match)

        # Right side: logs
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        right.addWidget(QLabel("Action log"))
        right.addWidget(self.log)

        btn_refresh = QPushButton("Ubdate List")
        btn_refresh.clicked.connect(self.refresh_all)
        right.addWidget(btn_refresh)

        layout.addLayout(left, 3)
        layout.addLayout(right, 2)
        self.setLayout(layout)

        self.refresh_all()

    def refresh_all(self):
        self.refresh_teams_combo()
        self.refresh_match_team_combos()
        self.refresh_stadiums()
        self.refresh_tournaments()
        self.refresh_players_select()
        self.refresh_matches_select()
        self.log.append("The lists have been updated")

    def refresh_teams_combo(self):
        teams = db.fetchall("SELECT team_id, name FROM Teams ORDER BY name")
        cur = self.t_select.currentData() if hasattr(self, "t_select") else None
        self.t_select.blockSignals(True)
        self.t_select.clear()
        self.t_select.addItem("---", 0)
        for tid, name in teams:
            self.t_select.addItem(name, tid)
        self.t_select.blockSignals(False)
        if cur:
            idx = self.t_select.findData(cur)
            if idx >= 0:
                self.t_select.setCurrentIndex(idx)
        # для p_team
        self.p_team.clear()
        self.p_team.addItem("---", 0)
        for tid, name in teams:
            self.p_team.addItem(name, tid)

    def refresh_players_select(self):
        players = db.fetchall("SELECT player_id, name FROM Players ORDER BY name")
        cur = self.p_select.currentData() if hasattr(self, "p_select") else None
        self.p_select.blockSignals(True)
        self.p_select.clear()
        self.p_select.addItem("---", 0)
        for pid, name in players:
            self.p_select.addItem(name, pid)
        self.p_select.blockSignals(False)
        if cur:
            idx = self.p_select.findData(cur)
            if idx >= 0:
                self.p_select.setCurrentIndex(idx)

    def refresh_matches_select(self):
        matches = db.fetchall("SELECT match_id, match_date, home_team_id, away_team_id FROM Matches ORDER BY match_date")
        self.m_select.blockSignals(True)
        self.m_select.clear()
        self.m_select.addItem("---", 0)
        for mid, mdate, hid, aid in matches:
            hname = db.fetchone("SELECT name FROM Teams WHERE team_id = ?", (hid,)) or ("",)
            aname = db.fetchone("SELECT name FROM Teams WHERE team_id = ?", (aid,)) or ("",)
            label = f"{mid}: {hname[0]} vs {aname[0]} ({mdate})"
            self.m_select.addItem(label, mid)
        self.m_select.blockSignals(False)

    def refresh_match_team_combos(self):
        teams = db.fetchall("SELECT team_id, name FROM Teams ORDER BY name")
        self.m_home.clear()
        self.m_away.clear()
        for tid, name in teams:
            self.m_home.addItem(name, tid)
            self.m_away.addItem(name, tid)

    def refresh_stadiums(self):
        self.m_stadium.clear()
        stadiums = db.fetchall("SELECT stadium_id, name FROM Stadiums ORDER BY name")
        for sid, name in stadiums:
            self.m_stadium.addItem(name, sid)

    def refresh_tournaments(self):
        self.m_tournament.clear()
        tourns = db.fetchall("SELECT tournament_id, name FROM Tournaments ORDER BY name")
        for tid, name in tourns:
            self.m_tournament.addItem(name, tid)

    # --- Team handlers ---
    def load_team_for_edit(self):
        tid = self.t_select.currentData()
        if not tid:
            self.t_name.clear(); self.t_country.clear(); self.t_coach.clear(); self.t_year.setValue(1900); self.t_city.clear()
            return
        row = db.fetchone("SELECT name,country,coach,founded_year,city FROM Teams WHERE team_id = ?", (tid,))
        if row:
            name, country, coach, year, city = row
            self.t_name.setText(name or "")
            self.t_country.setText(country or "")
            self.t_coach.setText(coach or "")
            self.t_year.setValue(year or 1900)
            self.t_city.setText(city or "")

    def add_team(self):
        name = self.t_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Error", "Enter the name of the command")
            return
        try:
            db.execute("INSERT INTO Teams (name,country,coach,founded_year,city) VALUES (?,?,?,?,?)",
                       (name, self.t_country.text().strip() or None, self.t_coach.text().strip() or None,
                        self.t_year.value(), self.t_city.text().strip() or None))
            self.log.append(f"✓ Добавлена команда: {name}")
            self.t_name.clear(); self.t_country.clear(); self.t_coach.clear(); self.t_year.setValue(1900); self.t_city.clear()
            self.refresh_all()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def update_team(self):
        tid = self.t_select.currentData()
        if not tid:
            QMessageBox.warning(self, "Error", "Select the command to edit")
            return
        try:
            db.execute("UPDATE Teams SET name=?, country=?, coach=?, founded_year=?, city=? WHERE team_id = ?",
                       (self.t_name.text().strip() or None, self.t_country.text().strip() or None,
                        self.t_coach.text().strip() or None, self.t_year.value(), self.t_city.text().strip() or None, tid))
            self.log.append(f"✓ The command has been updated: {self.t_name.text().strip()}")
            self.refresh_all()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def delete_team(self):
        tid = self.t_select.currentData()
        if not tid:
            QMessageBox.warning(self, "Error", "Select the command to delete")
            return
        cnt_players = db.fetchone("SELECT COUNT(*) FROM Players WHERE team_id = ?", (tid,))[0]
        cnt_matches = db.fetchone("SELECT COUNT(*) FROM Matches WHERE home_team_id = ? OR away_team_id = ?", (tid, tid))[0]
        if cnt_players > 0 or cnt_matches > 0:
            QMessageBox.warning(self, "Cannot be deleted", "The command is used in players or matches")
            return
        ok = QMessageBox.question(self, "Delete", "Delete the command permanently?", QMessageBox.Yes | QMessageBox.No)
        if ok == QMessageBox.Yes:
            try:
                db.execute("DELETE FROM Teams WHERE team_id = ?", (tid,))
                self.log.append(f"✓ The command was deleted id={tid}")
                self.refresh_all()
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    # --- Player handlers ---
    def load_player_for_edit(self):
        pid = self.p_select.currentData()
        if not pid:
            self.p_name.clear(); self.p_pos.clear(); self.p_num.setValue(10); self.p_nat.clear(); self.p_team.setCurrentIndex(0)
            return
        row = db.fetchone("SELECT name,position,number,nationality,team_id FROM Players WHERE player_id = ?", (pid,))
        if row:
            name, pos, num, nat, team_id = row
            self.p_name.setText(name or "")
            self.p_pos.setText(pos or "")
            self.p_num.setValue(num or 10)
            self.p_nat.setText(nat or "")
            if team_id:
                idx = self.p_team.findData(team_id)
                if idx >= 0:
                    self.p_team.setCurrentIndex(idx)

    def add_player(self):
        name = self.p_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Error", "Enter the player's name")
            return
        team_id = self.p_team.currentData()
        try:
            db.execute("INSERT INTO Players (name,position,number,nationality,team_id) VALUES (?,?,?,?,?)",
                       (name, self.p_pos.text().strip() or None, self.p_num.value(), self.p_nat.text().strip() or None,
                        team_id if team_id!=0 else None))
            self.log.append(f"✓ A player has been added: {name}")
            self.p_name.clear(); self.p_pos.clear(); self.p_num.setValue(10); self.p_nat.clear(); self.p_team.setCurrentIndex(0)
            self.refresh_all()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def update_player(self):
        pid = self.p_select.currentData()
        if not pid:
            QMessageBox.warning(self, "Error", "Select a player to edit")
            return
        try:
            team_id = self.p_team.currentData()
            db.execute("UPDATE Players SET name=?, position=?, number=?, nationality=?, team_id=? WHERE player_id = ?",
                       (self.p_name.text().strip() or None, self.p_pos.text().strip() or None,
                        self.p_num.value(), self.p_nat.text().strip() or None, team_id if team_id!=0 else None, pid))
            self.log.append(f"✓ The player has been updated: {self.p_name.text().strip()}")
            self.refresh_all()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def delete_player(self):
        pid = self.p_select.currentData()
        if not pid:
            QMessageBox.warning(self, "Error", "Select the player to remove")
            return
        ok = QMessageBox.question(self, "Delete", "Remove the player permanently?", QMessageBox.Yes | QMessageBox.No)
        if ok == QMessageBox.Yes:
            try:
                db.execute("DELETE FROM Players WHERE player_id = ?", (pid,))
                self.log.append(f"✓ Player deleted id={pid}")
                self.refresh_all()
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

    # --- Match handlers ---
    def load_match_for_edit(self):
        mid = self.m_select.currentData()
        if not mid:
            self.m_home.setCurrentIndex(0); self.m_away.setCurrentIndex(0); self.m_home_score.setValue(0); self.m_away_score.setValue(0)
            self.m_stadium.setCurrentIndex(0); self.m_tournament.setCurrentIndex(0); self.m_date.setDate(QDate.currentDate()); self.m_round.clear()
            return
        row = db.fetchone("SELECT home_team_id, away_team_id, home_score, away_score, stadium_id, tournament_id, match_date, round FROM Matches WHERE match_id = ?", (mid,))
        if row:
            hid, aid, hs, ascore, sid, tid, mdate, rnd = row
            idx = self.m_home.findData(hid)
            if idx >= 0: self.m_home.setCurrentIndex(idx)
            idx = self.m_away.findData(aid)
            if idx >= 0: self.m_away.setCurrentIndex(idx)
            self.m_home_score.setValue(hs or 0)
            self.m_away_score.setValue(ascore or 0)
            idx = self.m_stadium.findData(sid)
            if idx >= 0: self.m_stadium.setCurrentIndex(idx)
            idx = self.m_tournament.findData(tid)
            if idx >= 0: self.m_tournament.setCurrentIndex(idx)
            try:
                self.m_date.setDate(QDate.fromString(mdate, "yyyy-MM-dd"))
            except:
                self.m_date.setDate(QDate.currentDate())
            self.m_round.setText(rnd or "")

    def add_match(self):
        home_id = self.m_home.currentData()
        away_id = self.m_away.currentData()
        if home_id == away_id:
            QMessageBox.warning(self, "Error", "The home and away teams cannot be the same")
            return
        hs = self.m_home_score.value()
        ascore = self.m_away_score.value()
        stadium_id = self.m_stadium.currentData()
        tourn_id = self.m_tournament.currentData()
        date = self.m_date.date().toString("yyyy-MM-dd")
        round_name = self.m_round.text().strip() or None
        try:
            db.execute("""INSERT INTO Matches (home_team_id, away_team_id, home_score, away_score, stadium_id, tournament_id, match_date, round)
                          VALUES (?,?,?,?,?,?,?,?)""",
                       (home_id, away_id, hs, ascore, stadium_id, tourn_id, date, round_name))
            self.log.append(f"✓ Added a match")
            self.m_home.setCurrentIndex(0); self.m_away.setCurrentIndex(0); self.m_home_score.setValue(0); self.m_away_score.setValue(0)
            self.m_stadium.setCurrentIndex(0); self.m_tournament.setCurrentIndex(0); self.m_date.setDate(QDate.currentDate()); self.m_round.clear()
            self.refresh_all()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def update_match(self):
        mid = self.m_select.currentData()
        if not mid:
            QMessageBox.warning(self, "Error", "Select a match to edit")
            return
        home_id = self.m_home.currentData()
        away_id = self.m_away.currentData()
        if home_id == away_id:
            QMessageBox.warning(self, "Error", "The home and away teams cannot be the same")
            return
        try:
            db.execute("""UPDATE Matches SET home_team_id=?, away_team_id=?, home_score=?, away_score=?, stadium_id=?, tournament_id=?, match_date=?, round=? WHERE match_id = ?""",
                       (home_id, away_id, self.m_home_score.value(), self.m_away_score.value(),
                        self.m_stadium.currentData(), self.m_tournament.currentData(),
                        self.m_date.date().toString("yyyy-MM-dd"), self.m_round.text().strip() or None, mid))
            self.log.append(f"✓ Updated the match id={mid}")
            self.refresh_all()
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def delete_match(self):
        mid = self.m_select.currentData()
        if not mid:
            QMessageBox.warning(self, "Error", "Select a match to delete")
            return
        ok = QMessageBox.question(self, "Delete", "Delete the match permanently?", QMessageBox.Yes | QMessageBox.No)
        if ok == QMessageBox.Yes:
            try:
                db.execute("DELETE FROM Matches WHERE match_id = ?", (mid,))
                self.log.append(f"✓ The match was deleted id={mid}")
                self.refresh_all()
            except Exception as e:
                QMessageBox.critical(self, "Error", str(e))

class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Authorization — Football Manager")
        self.resize(400, 250)
        self.init_ui()
        self.apply_styles()

    def init_ui(self):
        layout = QVBoxLayout()
        title = QLabel("⚽ Football Manager")
        title.setFont(QFont("Arial", 18, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        form = QFormLayout()
        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.Password)
        form.addRow("Login:", self.username)
        form.addRow("Password:", self.password)
        layout.addLayout(form)

        # self.role_box = QComboBox()
        # self.role_box.addItems(["User", "Admin"])
        # layout.addWidget(self.role_box)

        btn_login = QPushButton("Enter")
        btn_login.clicked.connect(self.try_login)
        layout.addWidget(btn_login)

        self.setLayout(layout)

    def apply_styles(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #1e1e2f;
                color: white;
                font-size: 14px;
            }
            QLineEdit, QComboBox {
                background-color: #2c2c3c;
                border: 1px solid #3a3a4f;
                border-radius: 6px;
                padding: 5px;
            }
            QPushButton {
                background-color: #0078d7;
                color: white;
                border-radius: 8px;
                padding: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1590ff;
            }
        """)

    def try_login(self):
        user = self.username.text().strip()
        pwd = self.password.text().strip()
        # Проверяем в БД таблицу Users
        row = db.fetchone("SELECT role FROM Users WHERE username = ? AND password = ?", (user, pwd))
        if row:
            role = row[0]
            is_admin = (role == 'admin')
            self.open_main(is_admin=is_admin, role_text=role)
        else:
            QMessageBox.warning(self, "Error", "Invalid username or password")

    def open_main(self, is_admin=False, role_text=None):
        # Передаём роль в главное окно; оно заблокирует выбор режима
        self.main = MainWindow(is_admin=is_admin, role_text=role_text)
        self.main.show()
        self.close()


class MainWindow(QWidget):
    def __init__(self, is_admin=False, role_text=None):
        super().__init__()
        self._auth_is_admin = is_admin
        self._auth_role_text = role_text
        self.setWindowTitle("Football Manager — PyQt5")
        self.resize(1100, 700)
        self.init_ui()

    def init_ui(self):
        v = QVBoxLayout()
        top_h = QHBoxLayout()
        self.user_type = QComboBox()
        self.user_type.addItems(["User", "Admin"])
        self.user_type.currentIndexChanged.connect(self.on_user_change)
        top_h.addWidget(QLabel("Mode:"))
        top_h.addWidget(self.user_type)
        btn_refresh = QPushButton("Update everything")
        btn_refresh.clicked.connect(self.reload_all_tabs)
        top_h.addStretch()
        top_h.addWidget(btn_refresh)
        v.addLayout(top_h)

        # Создаём вкладки и добавляем их в QTabWidget
        self.tabs = QTabWidget()
        self.teams_tab = TeamsTab(self)
        self.players_tab = PlayersTab(self)
        self.stadiums_tab = StadiumsTab(self)
        self.matches_tab = MatchesTab(self)
        self.admin_tab = AdminTab(self)

        self.tabs.addTab(self.teams_tab, "Teams")
        self.tabs.addTab(self.players_tab, "Players")
        self.tabs.addTab(self.stadiums_tab, "Stadiums")
        self.tabs.addTab(self.matches_tab, "Matches")
        self.tabs.addTab(self.admin_tab, "Admin")

        v.addWidget(self.tabs)

        self.setLayout(v)
        # Устанавливаем режим из авторизации и блокируем выбор
        if self._auth_role_text is not None:
            self.user_type.setCurrentIndex(1 if self._auth_is_admin else 0)
        else:
            self.user_type.setCurrentIndex(0)
        # Блокируем возможность менять режим вручную после входа
        self.user_type.setEnabled(False)
        # Применяем ограничения доступа к табам
        self.on_user_change(self.user_type.currentIndex())

    def on_user_change(self, idx):
        # 0 - user, 1 - admin
        is_admin = (idx == 1)
        self.tabs.setTabEnabled(self.tabs.indexOf(self.admin_tab), is_admin)
        # optionally disable admin UX in other tabs if not admin
        # but here only admin tab is gated
        if not is_admin:
            self.tabs.setCurrentWidget(self.teams_tab)

    def reload_all_tabs(self):
        self.teams_tab.load_data()
        self.players_tab.load_data()
        self.stadiums_tab.load_data()
        self.matches_tab.load_data()
        self.admin_tab.refresh_all()
        QMessageBox.information(self, "Update", "The data has been updated")

# run

def main():
    app = QApplication(sys.argv)
    login = LoginWindow()
    login.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()

Football Manager Desktop Application  

About the Project 

This is a desktop application for managing football data, developed in Python using **SQLite3** for data storage and **PyQt5** for the graphical interface. The project includes a database of football teams, players, stadiums, tournaments, and matches, as well as an interactive interface for viewing, editing, and exporting data.


Technologies  

Python 3.12+  
SQLite3 – Relational database  
PyQt5 – Library for building graphical interfaces  
ReportLab – PDF report generation  
Pandas – Data processing and analysis  
Jupyter Notebook – Initial development and database population  


Database Structure  

The database **football_t.db** contains the following tables:  

| Table         | Description |  
|---------------|-------------|  
| **Users**     | Users (administrators and regular users) |  
| **Teams**     | Football teams (name, country, coach, year founded) |  
| **Players**   | Players (name, position, number, nationality, team) |  
| **Stadiums**  | Stadiums (name, city, capacity, year built) |  
| **Tournaments** | Tournaments (name, season, country, sponsor, prize pool) |  
| **Matches**   | Matches (teams, score, stadium, tournament, date, round) |  


Application Features  

Authentication  
- Login with username and password from the `Users` table  
- Role-based access: **user** (view only) and **admin** (full access)  

Main Sections  

1. **Teams**  
   - View team list with sorting and search  
   - Export to CSV and PDF  
   - View squad of selected team  

2. **Players**  
   - Filter by position, number, nationality  
   - Search by name  
   - Export to PDF  

3. **Stadiums**  
   - Sort by capacity, name, city  
   - Export to PDF  

4. **Matches**  
   - Filter by team and tournament  
   - Display tournament bracket as a tree view  
   - Export to PDF  

5. **Administration**  
   - Add/edit/delete teams, players, matches  
   - Action log  
   - Refresh all lists  


SQL Queries (Examples)  

Jupyter Notebook implements advanced SQL queries:  
- **JOIN** – Combine data from multiple tables (matches, teams, stadiums)  
- **GROUP BY + SUM** – Calculate total goals per team  
- **GROUP BY + AVG** – Average stadium capacity per city  
- **GROUP BY + COUNT** – Number of matches per team  
- **UNION** – Combine lists of teams and stadiums  


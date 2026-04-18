import pymysql

# Patch PyMySQL to behave like MySQLdb so Django can use it
pymysql.install_as_MySQLdb()
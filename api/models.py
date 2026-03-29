from sqlalchemy import Column, Integer, String, BigInteger, DateTime, text
from sqlalchemy.dialects.postgresql import INET
from database import Base

class RadCheck(Base):
    __tablename__ = "radcheck"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), nullable=False, default="", index=True)
    attribute = Column(String(64), nullable=False, default="")
    op = Column(String(2), nullable=False, default="==")
    value = Column(String(253), nullable=False, default="")

class RadReply(Base):
    __tablename__ = "radreply"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), nullable=False, default="")
    attribute = Column(String(64), nullable=False, default="")
    op = Column(String(2), nullable=False, default="=")
    value = Column(String(253), nullable=False, default="")

class RadUserGroup(Base):
    __tablename__ = "radusergroup"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), nullable=False, default="", index=True)
    groupname = Column(String(64), nullable=False, default="")
    priority = Column(Integer, nullable=False, default=0)

class RadGroupReply(Base):
    __tablename__ = "radgroupreply"
    id = Column(Integer, primary_key=True, index=True)
    groupname = Column(String(64), nullable=False, default="")
    attribute = Column(String(64), nullable=False, default="")
    op = Column(String(2), nullable=False, default="=")
    value = Column(String(253), nullable=False, default="")

class RadAcct(Base):
    __tablename__ = "radacct"
    radacctid = Column(BigInteger, primary_key=True, index=True)
    acctsessionid = Column(String(64), nullable=False, default="", index=True)
    acctuniqueid = Column(String(32), nullable=False, default="")
    username = Column(String(64), nullable=False, default="", index=True)
    realm = Column(String(64), nullable=False, default="")
    nasipaddress = Column(INET, nullable=True)
    nasportid = Column(String(32), nullable=True)
    nasporttype = Column(String(32), nullable=True)
    acctstarttime = Column(DateTime(timezone=True), nullable=True)
    acctupdatetime = Column(DateTime(timezone=True), nullable=True)
    acctstoptime = Column(DateTime(timezone=True), nullable=True)
    acctinterval = Column(Integer, nullable=True)
    acctsessiontime = Column(Integer, nullable=True)
    acctauthentic = Column(String(32), nullable=True)
    connectinfo_start = Column(String(128), nullable=True)
    connectinfo_stop = Column(String(128), nullable=True)
    acctinputoctets = Column(BigInteger, nullable=True)
    acctoutputoctets = Column(BigInteger, nullable=True)
    calledstationid = Column(String(50), nullable=True)
    callingstationid = Column(String(50), nullable=True)
    acctterminatecause = Column(String(32), nullable=True)
    servicetype = Column(String(32), nullable=True)
    framedprotocol = Column(String(32), nullable=True)
    framedipaddress = Column(INET, nullable=True)

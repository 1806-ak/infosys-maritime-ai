"""Copilot-only launcher; reference simulators remain untouched."""
import member2_server
from member2_delivery import install
install(member2_server.server)
app=member2_server.app

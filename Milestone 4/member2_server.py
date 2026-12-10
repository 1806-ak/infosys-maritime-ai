"""uvicorn member2_server:app; imports the unmodified base app then adds extensions."""
import server
from member2_extension import install
install(server)
app=server.app

from member2_quality import install as install_quality
install_quality(server)

from member2_conversation import install as install_conversation
install_conversation(server)

from member2_v4 import install as install_v4
install_v4(server)

from member2_v4 import install as install_v4
install_v4(server)

# Installation

## Install Java 17 & Download Kafka
```
# 1. Update packages and install Java 17
sudo apt update && sudo apt upgrade -y
sudo apt install -y openjdk-17-jre-headless wget

# 2. Verify Java installation
java -version

# 3. Download the Apache Kafka binary archive
# Download Apache Kafka 4.4.0
wget https://dlcdn.apache.org/kafka/4.4.0/kafka_2.13-4.4.0.tgz

# Optional: verify the checksum
wget https://downloads.apache.org/kafka/4.4.0/kafka_2.13-4.4.0.tgz.sha512
sha512sum kafka_2.13-4.4.0.tgz   # compare with the contents of the .sha512 file

# 4. Extract and move to /opt/kafka
tar -xzf kafka_2.13-4.4.0.tgz
sudo mv kafka_2.13-4.4.0 /opt/kafka
rm kafka_2.13-4.4.0.tgz
```

## 2. Create User, Directories & Config
```
# 1. Create kafka user and data directory
sudo useradd -r -s /bin/false kafka
sudo mkdir -p /var/lib/kafka/data
sudo chown -R kafka:kafka /opt/kafka /var/lib/kafka

# 2. Back up default config and write the 4.4.0 KRaft server.properties
sudo mv /opt/kafka/config/server.properties /opt/kafka/config/server.properties.bak

sudo tee /opt/kafka/config/server.properties << 'EOF'
process.roles=broker,controller
node.id=1
controller.quorum.bootstrap.servers=localhost:9093

listeners=PLAINTEXT://0.0.0.0:9092,CONTROLLER://0.0.0.0:9093
advertised.listeners=PLAINTEXT://<EC2_IP_OR_DNS>:9092
inter.broker.listener.name=PLAINTEXT
controller.listener.names=CONTROLLER
listener.security.protocol.map=CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT

log.dirs=/var/lib/kafka/data

offsets.topic.replication.factor=1
transaction.state.log.replication.factor=1
transaction.state.log.min.isr=1
EOF

sudo chown kafka:kafka /opt/kafka/config/server.properties

```

## 3. Format Storage & Start Kafka via `systemd`
```
# 1. Generate Cluster ID and format log directory
KAFKA_CLUSTER_ID="$(/opt/kafka/bin/kafka-storage.sh random-uuid)"
sudo -u kafka /opt/kafka/bin/kafka-storage.sh format --standalone -t $KAFKA_CLUSTER_ID -c /opt/kafka/config/server.properties

# 2. Create systemd service unit
# (If your EC2 instance has 2 GB RAM or less, change -Xmx2G -Xms2G to -Xmx1G -Xms1G)
sudo tee /etc/systemd/system/kafka.service << 'EOF'
[Unit]
Description=Apache Kafka 4.4.0 Server
Requires=network.target
After=network.target

[Service]
Type=simple
User=kafka
Group=kafka
Environment="KAFKA_HEAP_OPTS=-Xmx2G -Xms2G"
ExecStart=/opt/kafka/bin/kafka-server-start.sh /opt/kafka/config/server.properties
ExecStop=/opt/kafka/bin/kafka-server-stop.sh
Restart=on-abnormal

[Install]
WantedBy=multi-user.target
EOF

# 3. Reload systemd, enable on boot, and start Kafka
sudo systemctl daemon-reload
sudo systemctl enable --now kafka
sudo systemctl status kafka

```
## 4. Test Topic Creation & Messaging
```
# Create a test topic
/opt/kafka/bin/kafka-topics.sh --create --topic test-events --bootstrap-server localhost:9092 --partitions 1 --replication-factor 1

# Send a test message
echo "hello kafka 4.4.0" | /opt/kafka/bin/kafka-console-producer.sh --topic test-events --bootstrap-server localhost:9092

# Read the message back
/opt/kafka/bin/kafka-console-consumer.sh --topic test-events --from-beginning --bootstrap-server localhost:9092 --max-messages 1

```

# Setup GUI 
## 1. Run Kafbat UI on Your EC2 Instance
SSH into your Ubuntu EC2 instance, install Docker if you haven't already, and start the Kafbat UI container bound strictly to 127.0.0.1 (localhost):
```
# 1. Install Docker (skip if already installed)
sudo apt update && sudo apt install -y docker.io
sudo systemctl enable --now docker

# 2. Run Kafbat UI pointing to your local Kafka broker on port 9092
sudo docker run -d \
  --name kafbat-ui \
  --restart unless-stopped \
  -p 127.0.0.1:8080:8080 \
  -e KAFKA_CLUSTERS_0_NAME="aws-ec2-kafka" \
  -e KAFKA_CLUSTERS_0_BOOTSTRAPSERVERS="172.17.0.1:9092" \
  -e DYNAMIC_CONFIG_ENABLED=true \
  ghcr.io/kafbat/kafka-ui:latest
```
Note on 172.17.0.1:9092: Because Kafbat UI runs inside a Docker container, localhost refers to the container itself. 172.17.0.1 is the default Docker bridge gateway IP that routes directly to your EC2 host's 0.0.0.0:9092 listener. (Alternatively, you can pass --network host and use localhost:9092.)

## 2. Connect Securely from Your Laptop (SSH Tunnel)
On your local laptop terminal (macOS, Linux, or Windows PowerShell), run an SSH port-forwarding command to tunnel your laptop's port 8080 to the EC2 instance's port 8080:

```
ssh -i /path/to/your-key.pem -L 8080:127.0.0.1:8080 ubuntu@<EC2_PUBLIC_IP> -N
```

## 3. Open the Dashboard in Your Browser
1. Open your browser on your laptop and go to http://localhost:8080.
2. You will see your aws-ec2-kafka cluster listed on the dashboard. From here you can create topics, inspect partitions, browse/produce messages, and monitor consumer groups



from direct.task import Task
from direct.showbase.ShowBase import ShowBase
from panda3d.core import *
from CollideObjectBase import *
from direct.task.Task import TaskManager
from direct.interval.IntervalGlobal import Sequence
from typing import Callable
import DefensePaths as defensePaths
import re
from direct.particles.ParticleEffect import ParticleEffect
from direct.interval.LerpInterval import LerpFunc
from direct.gui.OnscreenText import OnscreenText

class Planet(SphereCollideObject):
    def __init__(self, loader: Loader, modelPath: str, parentNode: NodePath, nodeName: str,
        texPath: str, posVec: Vec3, scaleVec: float):
        super(Planet, self).__init__(loader, modelPath, parentNode, nodeName, Vec3(0, 0, 0), 1.5)
        self.modelNode.setPos(posVec)
        self.modelNode.setScale(scaleVec)
        self.modelNode.setName(nodeName)
        tex = loader.loadTexture(texPath)
        self.modelNode.setTexture(tex, 1)

class Universe(InverseSphereCollideObject):
    def __init__(self, loader: Loader, modelPath: str, parentNode: NodePath, nodeName: str,
        texPath: str, posVec: Vec3, scaleVec: float):
        super(Universe, self).__init__(loader, modelPath, parentNode, nodeName, Vec3(0, 0, 0), 0.9)
        self.modelNode.setPos(posVec)
        self.modelNode.setScale(scaleVec)
        self.modelNode.setName(nodeName)
        tex = loader.loadTexture(texPath)
        self.modelNode.setTexture(tex, 1)


class SpaceStation(CapsuleCollidableObject):
    def __init__(self, loader: Loader, modelPath: str, parentNode: NodePath, nodeName: str,
        posVec: Vec3, scaleVec: float):
        super(SpaceStation, self).__init__(loader, modelPath, parentNode, nodeName, 1, -1, 5, 1, -1, -5, 10)
        self.modelNode.setPos(posVec)
        self.modelNode.setScale(scaleVec)

class Drone(SphereCollideObject):
    droneCount = 0
    def __init__(self, loader: Loader, modelPath: str, parentNode: NodePath, nodeName: str,
        texPath: str, posVec: Vec3, scaleVec: float, cTrav: CollisionTraverser, accept: Callable[[str, Callable], None], camera: NodePath):
        super(Drone, self).__init__(loader, modelPath, parentNode, nodeName, Vec3(0, 0, 0), 3)
        self.modelNode.setPos(posVec)
        self.modelNode.setScale(scaleVec)
        self.modelNode.setName(nodeName)
        tex = loader.loadTexture(texPath)
        self.modelNode.setTexture(tex, 1)
        self.traverser = cTrav
        self.accept = accept
        self.render = parentNode
        self.camera = camera
        self.loader = loader

        self.cntExplode = 0
        self.explodeIntervals = {}

        self.setParticles()

        self.traverser.traverse(self.render)
        self.handler = CollisionHandlerEvent()

        self.handler.addInPattern("collider")
        self.accept("collider", self.HandleInto)

        self.traverser.addCollider(self.collisionNode, self.handler)

        self.setAudio()

    def HandleInto(self, entry):
        fromNode = entry.getFromNodePath().getName()
        print("fromNode: " + fromNode)
        intoNode = entry.getIntoNodePath().getName()
        print("intoNode: " + intoNode)
        intoPosition = Vec3(entry.getSurfacePoint(self.render))

        tempVar = fromNode.split("_")
        print("tempVar: " + str(tempVar))
        shooter = tempVar[0]
        print("shooter: " + str(shooter))
        tempVar = intoNode.split("-")
        print("tempVar1: " + str(tempVar))
        tempVar = intoNode.split("_")
        print("tempVar2: " + str(tempVar))
        victim = tempVar[0]
        print("victim: " + str(victim))

        pattern = r"[0-9]"
        strippedString = re.sub(pattern, "", victim)

        if (strippedString == "Player"):
            print(victim, "collided at", intoPosition)
            Orbiter.shipHealth -= 1
            Orbiter.decreaseHealth(self)
            print(Orbiter.shipHealth)
            if Orbiter.shipHealth < 1:
                self.camera.reparentTo(self.render)
                self.camera.setFluidPos(intoPosition[0], intoPosition[1], intoPosition[2] + 1000)
                self.camera.lookAt(intoPosition)

                posInterval0 = self.camera.posInterval(20, Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 5000), startPos = Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 1000))
                posInterval1 = self.camera.posInterval(20, Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 1000), startPos = Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 5000))

                self.travelRoute = Sequence(posInterval0, posInterval1, name="GameOver")

                self.travelRoute.loop()
                Orbiter.DestroyObject(self, victim, intoPosition)

    def setParticles(self):
            self.explodeEffects = ParticleEffect()
            self.explodeEffects.loadConfig("./Assets/Part-Efx/default_efx.ptf")
            self.explodeEffects.setScale(70)
            self.explodeNode = self.render.attachNewNode("ExplosionEfx")

    def Explode(self):
        self.cntExplode += 1
        tag = "finalParticle-" + str(self.cntExplode)

        self.explodeIntervals[tag] = LerpFunc(self.ExplodeLight, duration = 2.0)
        self.explodeIntervals[tag].start()

    def ExplodeLight(self, t):
        if t == 1.0 and self.explodeEffects:
            self.explodeEffects.disable()
        elif t == 0:
            self.explodeEffects.start(self.explodeNode)

    def setAudio(self):
        load = "./Assets/Sounds/kenney_sci-fi-sounds/Audio/"
        self.healthyDamageSound = self.loader.loadSfx(load + "laserLarge_000.ogg")
        self.injuriedDamageSound = self.loader.loadSfx(load + "laserLarge_001.ogg")
        self.criticalSound = self.loader.loadSfx(load + "spaceEngine_000.ogg")
        self.explosionSound = self.loader.loadSfx(load + "explosionCrunch_001.ogg")


class XYZDrone(SphereCollideObject):
    def __init__(self, loader: Loader, modelPath: str, parentNode: NodePath, nodeName: str,
        posVec: Vec3, RGB: tuple):
        super(XYZDrone, self).__init__(loader, modelPath, parentNode, nodeName, Vec3(0, 0, 0), 3)
        self.modelNode.setPos(posVec)
        tex = self.modelNode.setColor(RGB)
        self.modelNode.setName(nodeName)

class Missile(SphereCollideObject):
    missileCount = 0
    fireModels = {}
    cNodes = {}
    collisionSolids = {}
    intervals = {}
    def __init__(self, loader: Loader, modelPath: str, parentNode: NodePath, nodeName: str, 
        posVec: Vec3, scaleVec: float = 1.0):
        super(Missile, self).__init__(loader, modelPath, parentNode, nodeName, Vec3(0, 0, 0), 3.0)
        self.modelNode.setScale(scaleVec)
        self.modelNode.setPos(posVec)

        Missile.missileCount += 1
        Missile.fireModels[nodeName] = self.modelNode
        Missile.cNodes[nodeName] = self.collisionNode

        # We retrieve the solid for our collisionNode
        Missile.collisionSolids[nodeName] = self.collisionNode.node().getSolid(0)
        #Missile.cNodes[nodeName].show()

        #print("Fire missle #" + str(Missile.missileCount))

class MissileATKDrone(SphereCollideObject):
    missileCount = 0
    fireModels = {}
    cNodes = {}
    collisionSolids = {}
    intervals = {}
    def __init__(self, loader: Loader, modelPath: str, parentNode: NodePath, nodeName: str, 
        posVec: Vec3, scaleVec: float = 1.0):
        super(MissileATKDrone, self).__init__(loader, modelPath, parentNode, nodeName, Vec3(0, 0, 0), 3.0)
        self.modelNode.setScale(scaleVec)
        self.modelNode.setPos(posVec)

        MissileATKDrone.missileCount += 1
        MissileATKDrone.fireModels[nodeName] = self.modelNode
        MissileATKDrone.cNodes[nodeName] = self.collisionNode

        # We retrieve the solid for our collisionNode
        MissileATKDrone.collisionSolids[nodeName] = self.collisionNode.node().getSolid(0)
        #MissileATKDrone.cNodes[nodeName].show()

        #print("Fire missle #" + str(Missile.missileCount))

class MissileCloudDrone(SphereCollideObject):
    missileCount = 0
    fireModels = {}
    cNodes = {}
    collisionSolids = {}
    intervals = {}
    def __init__(self, loader: Loader, modelPath: str, parentNode: NodePath, nodeName: str, 
        posVec: Vec3, scaleVec: float = 1.0):
        super(MissileCloudDrone, self).__init__(loader, modelPath, parentNode, nodeName, Vec3(0, 0, 0), 3.0)
        self.modelNode.setScale(scaleVec)
        self.modelNode.setPos(posVec)

        MissileCloudDrone.missileCount += 1
        MissileCloudDrone.fireModels[nodeName] = self.modelNode
        MissileCloudDrone.cNodes[nodeName] = self.collisionNode

        # We retrieve the solid for our collisionNode
        MissileCloudDrone.collisionSolids[nodeName] = self.collisionNode.node().getSolid(0)
        #MissileCloudDrone.cNodes[nodeName].show()

        #print("Fire missle #" + str(Missile.missileCount))

class Orbiter(SphereCollideObject):
    numOrbits = 0
    velocity = 0.005
    cloudTimer = 240
    droneATKCount = 0
    droneCloudCount = 0
    shipHealth = 10
    text = TextNode("node name")
    def __init__(self, loader: Loader, taskMgr: TaskManager, cTrav: CollisionTraverser, accept: Callable[[str, Callable], None], camera: NodePath, modelPath: str, parentNode: NodePath, nodeName: str,
        scaleVec: Vec3, texPath: str, centralObject: PlacedObject, orbitRadius: float, orbitType: str, staringAt: Vec3):
        super(Orbiter, self).__init__(loader, modelPath, parentNode, nodeName, Vec3(0, 0, 0), 3.2)
        self.taskMgr = taskMgr
        self.accept = accept
        self.camera = camera
        self.render = parentNode
        self.loader = loader
        self.orbitType = orbitType
        self.modelNode.setScale(scaleVec)
        tex = loader.loadTexture(texPath)
        self.modelNode.setTexture(tex, 1)
        self.orbitObject = centralObject
        self.orbitRadius = orbitRadius
        self.staringAt = staringAt
        Orbiter.numOrbits += 1
        self.shipName = nodeName

        self.cloudClock = 0
        self.taskFlag = "Traveler-" + str(Orbiter.numOrbits)
        taskMgr.add(self.Orbit, self.taskFlag)
        
        self.attack = 0
        self.droneDistance = 3500
        self.droneBay = 5
        self.droneReload = 2
        self.droneDoor = 5
        self.cloud = 0

        self.cntExplode = 0
        self.explodeIntervals = {}
        self.traverser = cTrav
        self.traverser.traverse(self.render)
        self.handler = CollisionHandlerEvent()
        self.handler2 = CollisionHandlerEvent()
        self.handler3 = CollisionHandlerEvent()

        self.handler.addInPattern("droneATK")
        self.accept("droneATK", self.HandleInto)

        self.handler3.addInPattern("droneCloud")
        self.accept("droneCloud", self.HandleAgain)

        self.handler2.addInPattern("collision")
        self.accept("collision", self.CollisionInto)

        self.taskMgr.add(self.checkIntervals, "checkAttack", 35)

        self.setStarterHP()

        self.setParticles()

        self.setAudio()

        #self.accept("o", self.Fire)

    def Orbit(self, task):
        if self.orbitType == "MLB":
            positionVec = defensePaths.BaseballSeams(task.time * Orbiter.velocity, self.numOrbits, 2.0)
            self.modelNode.setPos(positionVec * self.orbitRadius + self.orbitObject.modelNode.getPos())
            self.traverser.addCollider(self.collisionNode, self.handler2)
            if self.attack:
                self.attack -= 1
                self.Fire()
            else:
                if not self.taskMgr.hasTaskNamed("DroneAttack"):
                    self.taskMgr.doMethodLater(0, self.DroneCool, "DroneAttack")
                    return Task.cont
        elif self.orbitType == "Cloud":
            if self.cloudClock < Orbiter.cloudTimer:
                self.cloudClock += 1
                if self.cloud:
                    self.cloud -= 1
                    self.FireATK()
                else:
                    if not self.taskMgr.hasTaskNamed("DroneCloud"):
                        self.taskMgr.doMethodLater(0, self.DroneCloud, "DroneCloud")
                        return Task.cont
            else:
                self.cloudClock = 0
                positionVec = defensePaths.Cloud()
                self.modelNode.setPos(positionVec * self.orbitRadius + self.orbitObject.modelNode.getPos())
                self.traverser.addCollider(self.collisionNode, self.handler2)

        self.modelNode.lookAt(self.staringAt.modelNode)
        return Task.cont

    def checkIntervals(self, task):
        for i in MissileATKDrone.intervals:
            if not MissileATKDrone.intervals[i].isPlaying():
                MissileATKDrone.cNodes[i].detachNode()
                MissileATKDrone.fireModels[i].detachNode()
                del MissileATKDrone.intervals[i]
                del MissileATKDrone.cNodes[i]
                del MissileATKDrone.fireModels[i]
                del MissileATKDrone.collisionSolids[i]
                break

        for i in MissileCloudDrone.intervals:
            if not MissileCloudDrone.intervals[i].isPlaying():
                MissileCloudDrone.cNodes[i].detachNode()
                MissileCloudDrone.fireModels[i].detachNode()
                del MissileCloudDrone.intervals[i]
                del MissileCloudDrone.cNodes[i]
                del MissileCloudDrone.fireModels[i]
                del MissileCloudDrone.collisionSolids[i]
                break

        return Task.cont

    def setAudio(self):
        load = "./Assets/Sounds/kenney_sci-fi-sounds/Audio/"
        self.healthyDamageSound = self.loader.loadSfx(load + "laserLarge_000.ogg")
        self.injuriedDamageSound = self.loader.loadSfx(load + "laserLarge_001.ogg")
        self.criticalSound = self.loader.loadSfx(load + "spaceEngine_000.ogg")
        self.explosionSound = self.loader.loadSfx(load + "explosionCrunch_001.ogg")

    def DroneCool(self, task):
        if task.time > self.droneReload:
            self.attack += 1
            if self.attack > 1:
                self.attack = 1
            return Task.done
        elif task.time <= self.droneReload:
            return Task.cont

    def DroneCloud(self, task):
            if task.time > self.droneReload:
                self.cloud += 1
                if self.cloud > 1:
                    self.cloud = 1
                return Task.done
            elif task.time <= self.droneReload:
                return Task.cont

    def Fire(self):
        if self.droneBay:
            travRate = self.droneDistance
            aim = self.render.getRelativeVector(self.modelNode, Vec3.forward())
            aim.normalize()
            fireSolution = aim * travRate
            inFront = aim * 150
            travVec = fireSolution + self.modelNode.getPos()
            self.droneBay -= 1
            tag = "Attack" + str(MissileATKDrone.missileCount)

            posVec = self.modelNode.getPos() + inFront
            currentATK = MissileATKDrone(self.loader, "./Assets/Spaceships/Phaser/Phaser/phaser.egg", self.render, tag, posVec, 4.0)

            self.traverser.addCollider(currentATK.collisionNode, self.handler)
            MissileATKDrone.intervals[tag] = currentATK.modelNode.posInterval(2.0, travVec, startPos = posVec, fluid = 1)
            MissileATKDrone.intervals[tag].start()
        else:
            if not self.taskMgr.hasTaskNamed("reload_drone"):
                self.taskMgr.doMethodLater(0, self.Reload_Drone, "reload_drone")
                return Task.cont

    def FireATK(self):
        if self.droneDoor:
            travRate = self.droneDistance
            aim = self.render.getRelativeVector(self.modelNode, Vec3.forward())
            aim.normalize()
            fireSolution = aim * travRate
            inFront = aim * 150
            travVec = fireSolution + self.modelNode.getPos()
            self.droneDoor -= 1
            tag = "Attack" + str(Orbiter.droneCloudCount)

            posVec = self.modelNode.getPos() + inFront
            currentATK = MissileCloudDrone(self.loader, "./Assets/Spaceships/Phaser/Phaser/phaser.egg", self.render, tag, posVec, 4.0)

            self.traverser.addCollider(currentATK.collisionNode, self.handler3)
            MissileCloudDrone.intervals[tag] = currentATK.modelNode.posInterval(2.0, travVec, startPos = posVec, fluid = 1)
            MissileCloudDrone.intervals[tag].start()
        else:
            if not self.taskMgr.hasTaskNamed("reload_cloud"):
                self.taskMgr.doMethodLater(0, self.Reload_Cloud, "reload_cloud")
                return Task.cont

    def Reload_Drone(self, task):
        if task.time > self.droneReload:
            self.droneBay += 1
            if self.droneBay > 1:
                self.droneBay = 1
            return Task.done
        elif task.time <= self.droneReload:
            return Task.cont

    def Reload_Cloud(self, task):
            if task.time > self.droneReload:
                self.droneDoor += 1
                if self.droneDoor > 1:
                    self.droneDoor = 1
                return Task.done
            elif task.time <= self.droneReload:
                return Task.cont

    def CollisionInto(self, entry):
        fromNode = entry.getFromNodePath().getName()
        print("fromNode: " + fromNode)
        intoNode = entry.getIntoNodePath().getName()
        print("intoNode: " + intoNode)
        intoPosition = Vec3(entry.getSurfacePoint(self.render))

        tempVar = fromNode.split("_")
        print("tempVar: " + str(tempVar))
        shooter = tempVar[0]
        print("shooter: " + str(shooter))
        tempVar = intoNode.split("-")
        print("tempVar1: " + str(tempVar))
        tempVar = intoNode.split("_")
        print("tempVar2: " + str(tempVar))
        victim = tempVar[0]
        print("victim: " + str(victim))

        pattern = r"[0-9]"
        strippedString = re.sub(pattern, "", victim)

        if (strippedString == "Player"):
            print(victim, "collided at", intoPosition)
            Orbiter.shipHealth -= 1
            self.decreaseHealth()
            print(Orbiter.shipHealth)
            if Orbiter.shipHealth < 1:
                self.camera.reparentTo(self.render)
                self.camera.setFluidPos(intoPosition[0], intoPosition[1], intoPosition[2] + 1000)
                self.camera.lookAt(intoPosition)
                posInterval0 = self.camera.posInterval(20, Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 5000), startPos = Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 1000))
                posInterval1 = self.camera.posInterval(20, Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 1000), startPos = Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 5000))

                self.travelRoute = Sequence(posInterval0, posInterval1, name="GameOver")

                self.travelRoute.loop()
                self.DestroyObject(victim, intoPosition)
                
    def HandleInto(self, entry):
        fromNode = entry.getFromNodePath().getName()
        print("fromNode: " + fromNode)
        intoNode = entry.getIntoNodePath().getName()
        print("intoNode: " + intoNode)
        intoPosition = Vec3(entry.getSurfacePoint(self.render))
        
        tempVar = fromNode.split("_")
        print("temVar: " + str(tempVar))
        shooter = tempVar[0]
        print("Shooter: " + str(shooter))
        tempVar = intoNode.split("-")
        print("TempVar1: " + str(tempVar))
        tempVar = intoNode.split("_")
        print("TempVar2: " + str(tempVar))
        victim = tempVar[0]
        print("Victim: " + str(victim))

        pattern = r"[0-9]"
        strippedString = re.sub(pattern, "", victim)

        if (strippedString == "Player"):
            print(victim, " hit at ", intoPosition)
            Orbiter.shipHealth -= 1
            self.decreaseHealth()
            print(Orbiter.shipHealth)
            if Orbiter.shipHealth < 1:
                self.camera.reparentTo(self.render)
                self.camera.setFluidPos(intoPosition[0], intoPosition[1], (intoPosition[2] + 1000))
                self.camera.lookAt(intoPosition)

                posInterval0 = self.camera.posInterval(20, Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 5000), startPos = Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 1000))
                posInterval1 = self.camera.posInterval(20, Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 1000), startPos = Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 5000))

                self.travelRoute = Sequence(posInterval0, posInterval1, name="GameOver")

                self.travelRoute.loop()

                self.DestroyObject(victim, intoPosition)

        pattern2 = r"[0-9999]"
        strippedString2 = re.sub(pattern2, "", shooter)
        print(strippedString2)
        
        if (strippedString2 == "Missile"):
            if (strippedString == "Drone" or strippedString == "Planet" or strippedString == "Space Station" or strippedString == "XDrone"
                or strippedString == "YDrone" or strippedString == "ZDrone" or strippedString == "Sentinel"):
                #print(victim, " hit at ", intoPosition)
                self.DestroyObject(victim, intoPosition)

        print(shooter, " is DONE.")
        MissileATKDrone.intervals[shooter].finish()

    def HandleAgain(self, entry):
        fromNode = entry.getFromNodePath().getName()
        print("fromNode: " + fromNode)
        intoNode = entry.getIntoNodePath().getName()
        print("intoNode: " + intoNode)
        intoPosition = Vec3(entry.getSurfacePoint(self.render))
        
        tempVar = fromNode.split("_")
        print("temVar: " + str(tempVar))
        shooter = tempVar[0]
        print("Shooter: " + str(shooter))
        tempVar = intoNode.split("-")
        print("TempVar1: " + str(tempVar))
        tempVar = intoNode.split("_")
        print("TempVar2: " + str(tempVar))
        victim = tempVar[0]
        print("Victim: " + str(victim))

        pattern = r"[0-9]"
        strippedString = re.sub(pattern, "", victim)

        if (strippedString == "Player"):
            print(victim, " hit at ", intoPosition)
            Orbiter.shipHealth -= 1
            self.decreaseHealth()
            print(Orbiter.shipHealth)
            if Orbiter.shipHealth < 1:
                self.camera.reparentTo(self.render)
                self.camera.setFluidPos(intoPosition[0], intoPosition[1], (intoPosition[2] + 1000))
                self.camera.lookAt(intoPosition)

                posInterval0 = self.camera.posInterval(20, Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 5000), startPos = Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 1000))
                posInterval1 = self.camera.posInterval(20, Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 1000), startPos = Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 5000))

                self.travelRoute = Sequence(posInterval0, posInterval1, name="GameOver")

                self.travelRoute.loop()

                self.DestroyObject(victim, intoPosition)

        pattern2 = r"[0-9999]"
        strippedString2 = re.sub(pattern2, "", shooter)
        print(strippedString2)
        
        if (strippedString2 == "Missile"):
            if (strippedString == "Drone" or strippedString == "Planet" or strippedString == "Space Station" or strippedString == "XDrone"
                or strippedString == "YDrone" or strippedString == "ZDrone" or strippedString == "Sentinel"):
                #print(victim, " hit at ", intoPosition)
                self.DestroyObject(victim, intoPosition)

        print(shooter, " is DONE.")
        MissileCloudDrone.intervals[shooter].finish()

    def DestroyObject(self, hitID, hitPosition):
        nodeID = self.render.find(hitID)
        nodeID.detachNode()

        self.explodeNode.setPos(hitPosition)
        self.Explode()

    def Explode(self):
        self.cntExplode += 1
        tag = "finalParticle-" + str(self.cntExplode)

        self.explodeIntervals[tag] = LerpFunc(self.ExplodeLight, duration = 2.0)
        self.explodeIntervals[tag].start()

    def ExplodeLight(self, t):
        if t == 1.0 and self.explodeEffects:
            self.explodeEffects.disable()
        elif t == 0:
            self.explodeEffects.start(self.explodeNode)

    def setParticles(self):
        self.explodeEffects = ParticleEffect()
        self.explodeEffects.loadConfig("./Assets/Part-Efx/default_efx.ptf")
        self.explodeEffects.setScale(70)
        self.explodeNode = self.render.attachNewNode("ExplosionEfx")

    def setStarterHP(self):
        Orbiter.text.setText("Health: " + str(Orbiter.shipHealth))
        Orbiter.text.setTextColor(0, 1, 0, 1)
        self.textNodePath = aspect2d.attachNewNode(Orbiter.text)
        self.textNodePath.setScale(0.1)
        self.textNodePath.setPos(-1.2, 0, 0.8)

    def decreaseHealth(self):
        if Orbiter.shipHealth > 6:
            Orbiter.text.setText("Health: " + str(Orbiter.shipHealth))
            self.healthyDamageSound.play()
        elif (Orbiter.shipHealth > 3 and Orbiter.shipHealth < 7):
            Orbiter.text.setText("Health: " + str(Orbiter.shipHealth))
            Orbiter.text.setTextColor(1, 1, 0, 1)
            self.injuriedDamageSound.play()
        elif (Orbiter.shipHealth > 0 and Orbiter.shipHealth < 4):
            Orbiter.text.setText("Health: " + str(Orbiter.shipHealth))
            Orbiter.text.setTextColor(1, 0, 0, 1)
            self.injuriedDamageSound.play()
            self.criticalSound.setVolume(0.5)
            self.criticalSound.setLoop(True)
            self.criticalSound.play()
        else:
            self.criticalSound.stop()
            self.explosionSound.setPlayRate(0.5)
            self.explosionSound.play()
            Orbiter.text.setText("Health: " + str(Orbiter.shipHealth))
            gameOver = TextNode("nodeName")
            gameOver.setText("GAME OVER")
            gameOver.setTextColor(1, 0, 0, 1)
            tNodePath = aspect2d.attachNewNode(gameOver)
            tNodePath.setScale(0.1)
            tNodePath.setPos(-0.3, 0, -0.3)

class Wanderer(SphereCollideObject):
    numWanderers = 0

    def __init__(self, loader: Loader, modelPath: str, parentNode: NodePath, nodeName: str, scaleVec: Vec3,
        texPath: str, staringAt: Vec3, cTrav: CollisionTraverser, accept: Callable[[str, Callable], None], camera: NodePath,
        startingPos: Vec3, pos1: Vec3, pos2: Vec3, daName: str):
        super(Wanderer, self).__init__(loader, modelPath, parentNode, nodeName, Vec3(0, 0, 0), 3.2)

        self.modelNode.setScale(scaleVec)
        tex = loader.loadTexture(texPath)
        self.modelNode.setTexture(tex, 1)
        self.staringAt = staringAt
        Wanderer.numWanderers += 1
        self.render = parentNode
        self.traverser = cTrav
        self.accept = accept
        self.camera = camera
        self.loader = loader
        self.startingPos = startingPos
        self.pos1 = pos1
        self.pos2 = pos2
        self.droneName = daName
        self.cntExplode = 0
        self.explodeIntervals = {}

        self.setParticles()

        self.setAudio()

        self.traverser.traverse(self.render)
        self.handler = CollisionHandlerEvent()

        self.handler.addInPattern("ram")
        self.accept("ram", self.HandleInto)

        self.traverser.addCollider(self.collisionNode, self.handler)

        posInterval0 = self.modelNode.posInterval(20, self.pos1, startPos = self.startingPos)
        posInterval1 = self.modelNode.posInterval(20, self.pos2, startPos = self.pos1)
        posInterval2 = self.modelNode.posInterval(20, self.startingPos, startPos = self.pos2)

        self.travelRoute = Sequence(posInterval0, posInterval1, posInterval2, name=self.droneName)

        self.travelRoute.loop()

    def HandleInto(self, entry):
        fromNode = entry.getFromNodePath().getName()
        print("fromNode: " + fromNode)
        intoNode = entry.getIntoNodePath().getName()
        print("intoNode: " + intoNode)
        intoPosition = Vec3(entry.getSurfacePoint(self.render))

        tempVar = fromNode.split("_")
        print("tempVar: " + str(tempVar))
        shooter = tempVar[0]
        print("shooter: " + str(shooter))
        tempVar = intoNode.split("-")
        print("tempVar1: " + str(tempVar))
        tempVar = intoNode.split("_")
        print("tempVar2: " + str(tempVar))
        victim = tempVar[0]
        print("victim: " + str(victim))

        pattern = r"[0-9]"
        strippedString = re.sub(pattern, "", victim)

        if (strippedString == "Player"):
            print(victim, "collided at", intoPosition)
            Orbiter.shipHealth -= 1
            Orbiter.decreaseHealth(self)
            print(Orbiter.shipHealth)
            if Orbiter.shipHealth < 1:
                self.camera.reparentTo(self.render)
                self.camera.setFluidPos(intoPosition[0], intoPosition[1], intoPosition[2] + 1000)
                self.camera.lookAt(intoPosition)

                posInterval0 = self.camera.posInterval(20, Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 5000), startPos = Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 1000))
                posInterval1 = self.camera.posInterval(20, Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 1000), startPos = Vec3(intoPosition[0], intoPosition[1], intoPosition[2] + 5000))

                self.travelRoute = Sequence(posInterval0, posInterval1, name="GameOver")

                self.travelRoute.loop()
                Orbiter.DestroyObject(self, victim, intoPosition)

    def setParticles(self):
            self.explodeEffects = ParticleEffect()
            self.explodeEffects.loadConfig("./Assets/Part-Efx/default_efx.ptf")
            self.explodeEffects.setScale(70)
            self.explodeNode = self.render.attachNewNode("ExplosionEfx")

    def Explode(self):
        self.cntExplode += 1
        tag = "finalParticle-" + str(self.cntExplode)

        self.explodeIntervals[tag] = LerpFunc(self.ExplodeLight, duration = 2.0)
        self.explodeIntervals[tag].start()

    def ExplodeLight(self, t):
        if t == 1.0 and self.explodeEffects:
            self.explodeEffects.disable()
        elif t == 0:
            self.explodeEffects.start(self.explodeNode)

    def setAudio(self):
        load = "./Assets/Sounds/kenney_sci-fi-sounds/Audio/"
        self.healthyDamageSound = self.loader.loadSfx(load + "laserLarge_000.ogg")
        self.injuriedDamageSound = self.loader.loadSfx(load + "laserLarge_001.ogg")
        self.criticalSound = self.loader.loadSfx(load + "spaceEngine_000.ogg")
        self.explosionSound = self.loader.loadSfx(load + "explosionCrunch_001.ogg")
    